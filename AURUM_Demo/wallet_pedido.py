"""Emisión local de pases de retiro. Los certificados se configuran en el servidor."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile


class WalletError(Exception):
    pass


def order_reference(order):
    return f"A-{order['id']:04d}"


def ready_change_message(order):
    quantity = order['pickup_quantity'] or order['cantidad']
    opening = 'Tu bebida está lista.' if quantity == 1 else 'Tu pedido está listo.'
    return f"{opening} Pedido {order_reference(order)} · %@. Muestra el QR al recoger."


def run_openssl(*arguments, data=None):
    try:
        return subprocess.run(['/usr/bin/openssl', *arguments], input=data,
                              capture_output=True, check=True, timeout=10).stdout
    except (subprocess.SubprocessError, OSError) as exc:
        raise WalletError('No se pudo verificar o firmar el pase de Wallet.') from exc


class PassIssuer:
    def __init__(self, config_path, public_root):
        try:
            config_path = Path(config_path).resolve()
            if config_path.is_relative_to(public_root):
                raise ValueError
            config = json.loads(config_path.read_text())
            self.pass_type = config['pass_type_identifier']
            self.team = config['team_identifier']
            if not re.fullmatch(r'pass\.[a-zA-Z0-9.-]+', self.pass_type):
                raise ValueError
            if not re.fullmatch(r'[A-Z0-9]{10}', self.team):
                raise ValueError
            self.certificate = self.private_file(config, 'certificate', config_path, public_root)
            self.key = self.private_file(config, 'private_key', config_path, public_root)
            self.wwdr = self.private_file(config, 'wwdr_certificate', config_path, public_root)
            self.password_file = (self.private_file(config, 'password_file', config_path, public_root)
                                  if config.get('password_file') else None)
            subject = run_openssl('x509', '-in', str(self.certificate), '-noout', '-subject',
                                  '-nameopt', 'sep_multiline').decode()
            if not re.search(r'^\s*UID\s*=\s*' + re.escape(self.pass_type) + r'\s*$', subject, re.M):
                raise ValueError
            if not re.search(r'^\s*OU\s*=\s*' + re.escape(self.team) + r'\s*$', subject, re.M):
                raise ValueError
            run_openssl('x509', '-in', str(self.certificate), '-checkend', '0', '-noout')
            self.images = {}
            for artwork in ('icon', 'logo', 'primaryLogo', 'thumbnail', 'background'):
                for suffix in ('', '@2x', '@3x'):
                    name = artwork + suffix + '.png'
                    self.images[name] = (public_root / 'assets' / ('wallet-' + name)).read_bytes()
            self.sign(b'{}')
        except (ValueError, KeyError, TypeError, OSError) as exc:
            raise WalletError('Revisa la configuración privada y los certificados de Wallet.') from exc

    @staticmethod
    def private_file(config, key, config_path, public_root):
        path = (config_path.parent / config[key]).resolve()
        if path.is_relative_to(public_root) or not path.is_file():
            raise ValueError
        return path

    def sign(self, manifest):
        with tempfile.TemporaryDirectory(prefix='aurum-pass-') as folder:
            source = Path(folder) / 'manifest.json'
            source.write_bytes(manifest)
            arguments = [
                'smime', '-binary', '-sign', '-in', str(source),
                '-signer', str(self.certificate), '-inkey', str(self.key),
                '-certfile', str(self.wwdr), '-outform', 'DER', '-md', 'sha256',
                '-passin', ('file:' + str(self.password_file)) if self.password_file else 'pass:'
            ]
            return run_openssl(*arguments)

    def build(self, row, *, simulated):
        order = dict(row)
        quantity = order['pickup_quantity'] or order['cantidad']
        closed = order['delivered_at'] is not None or bool(order['refund_blocks_pickup'])
        state = 'Recibido'
        if order.get('preparing_at') is not None:
            state = 'En preparación'
        if order['ready_at'] is not None:
            state = 'Listo'
        if order['delivered_at'] is not None:
            state = 'Entregado'
        if order['refund_blocks_pickup']:
            state = 'Cancelado'
        state_field = {'key': 'state', 'label': 'ESTADO', 'value': state}
        if state == 'Listo':
            state_field['changeMessage'] = ready_change_message(order)
        payload = {
            'formatVersion': 1,
            'passTypeIdentifier': self.pass_type,
            'teamIdentifier': self.team,
            'serialNumber': 'pedido-' + order['request_id'],
            'organizationName': 'Santevani Specialty Coffee',
            'description': f"Pase de retiro Santevani · Pedido {order_reference(order)}",
            'backgroundColor': 'rgb(27, 52, 45)',
            'foregroundColor': 'rgb(255, 247, 235)',
            'labelColor': 'rgb(212, 186, 148)',
            'voided': closed,
            'barcodes': [{
                'format': 'PKBarcodeFormatQR',
                'message': order['token'],
                'messageEncoding': 'iso-8859-1',
                'altText': order_reference(order)
            }],
            'generic': {
                'headerFields': [{'key': 'order', 'label': 'PEDIDO', 'value': order_reference(order)}],
                'primaryFields': [state_field],
                'secondaryFields': [
                    {'key': 'drink', 'label': 'BEBIDA', 'value': f"{quantity} × {order['bebida']}"}
                ],
                'backFields': [{
                    'key': 'instructions', 'label': 'SANTEVANI SPECIALTY COFFEE',
                    'value': 'Muestra el QR al recoger tu pedido. ' +
                             ('Este pedido es de prueba.' if simulated else 'Conserva tu comprobante de compra.')
                }]
            }
        }
        payload['posterGeneric'] = {
            'headerFields': payload['generic']['headerFields'],
            'primaryFields': [state_field, payload['generic']['secondaryFields'][0]],
            'backFields': payload['generic']['backFields']
        }
        return self.package(payload)

    def package(self, payload):
        files = {'pass.json': json.dumps(payload, ensure_ascii=False).encode(), **self.images}
        manifest = json.dumps({name: hashlib.sha1(data).hexdigest() for name, data in files.items()}).encode()
        files.update({'manifest.json': manifest, 'signature': self.sign(manifest)})
        package = BytesIO()
        with zipfile.ZipFile(package, 'w', zipfile.ZIP_DEFLATED) as archive:
            for name, data in files.items():
                archive.writestr(name, data)
        return package.getvalue()

    def build_member(self, member, since, public_url=None):
        """Pase de miembro de Santevani CLUB: nombre, número, fecha de alta y un QR que identifica al miembro."""
        name = {'key': 'name', 'label': 'MIEMBRO', 'value': member['nombre']}
        number = {'key': 'number', 'label': 'NÚMERO', 'value': member['numero']}
        joined = {'key': 'since', 'label': 'DESDE', 'value': since}
        back = [
            {'key': 'about', 'label': 'SANTEVANI CLUB',
             'value': 'Tu pase de miembro. Te avisaremos primero de nuevas bebidas, eventos y lo que preparamos para los miembros.'},
            {'key': 'privacy', 'label': 'PRIVACIDAD',
             'value': (f'{public_url}/privacidad.html' if public_url else 'Consulta la política de privacidad en la página de Santevani.')},
        ]
        payload = {
            'formatVersion': 1,
            'passTypeIdentifier': self.pass_type,
            'teamIdentifier': self.team,
            'serialNumber': 'miembro-' + member['token'],
            'organizationName': 'Santevani Specialty Coffee',
            'description': f"Santevani CLUB · Miembro {member['numero']}",
            'backgroundColor': 'rgb(27, 52, 45)',
            'foregroundColor': 'rgb(255, 247, 235)',
            'labelColor': 'rgb(212, 186, 148)',
            'sharingProhibited': True,
            'barcodes': [{
                'format': 'PKBarcodeFormatQR',
                'message': member['token'],
                'messageEncoding': 'iso-8859-1',
                'altText': member['numero'],
            }],
            'generic': {
                'headerFields': [{'key': 'club', 'label': 'SANTEVANI', 'value': 'CLUB'}],
                'primaryFields': [name],
                'secondaryFields': [number, joined],
                'backFields': back,
            },
            'posterGeneric': {
                'headerFields': [{'key': 'club', 'label': 'SANTEVANI', 'value': 'CLUB'}],
                'primaryFields': [name, number],
                'secondaryFields': [joined],
                'backFields': back,
            },
        }
        return self.package(payload)
