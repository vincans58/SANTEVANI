-- Propuesta para un proyecto Supabase de pruebas. Ejecutar como rol de migración.
-- Mantener aurum_private fuera de Exposed schemas. No contiene datos reales.
begin;

create schema aurum_private;
revoke all on schema aurum_private from public, anon, authenticated, service_role;
grant usage on schema aurum_private to authenticated;

create table aurum_private.staff (
  user_id uuid primary key references auth.users(id) on delete cascade
);
alter table aurum_private.staff enable row level security;
revoke all on aurum_private.staff from public, anon, authenticated, service_role;
grant select (user_id) on aurum_private.staff to authenticated;
create policy read_own_membership on aurum_private.staff for select to authenticated
  using (user_id = (select auth.uid()));

create function aurum_private.is_staff()
returns boolean
language sql stable security invoker set search_path = ''
as $$
  select coalesce((auth.jwt() ->> 'is_anonymous') = 'false', false)
    and exists (
      select 1 from aurum_private.staff where user_id = (select auth.uid())
    );
$$;

create table aurum_private.orders (
  id uuid primary key default gen_random_uuid(),
  created_by uuid not null,
  request_id uuid not null,
  token uuid not null unique default gen_random_uuid(),
  beverage text not null check (beverage in ('Mont Blanc', 'Espresso', 'Flat White')),
  quantity integer not null check (quantity between 1 and 8),
  created_at timestamptz not null default clock_timestamp(),
  ready_at timestamptz,
  delivered_at timestamptz,
  unique (created_by, request_id),
  check (ready_at is null or ready_at >= created_at),
  check (delivered_at is null or (ready_at is not null and delivered_at >= ready_at))
);
create index aurum_orders_created on aurum_private.orders (created_at desc, id desc);

alter table aurum_private.orders enable row level security;
revoke all on aurum_private.orders from public, anon, authenticated, service_role;
grant select (id, beverage, quantity, created_at, ready_at, delivered_at)
  on aurum_private.orders to authenticated;
create policy staff_read_orders on aurum_private.orders for select to authenticated
  using ((select aurum_private.is_staff()));

-- Implementación privilegiada confinada al esquema privado.
-- El propietario puede omitir RLS. Cada operación verifica la membresía actual.
create function aurum_private.register_order(p_request_id uuid, p_beverage text, p_quantity integer)
returns jsonb
language plpgsql security definer set search_path = ''
as $$
declare
  actor uuid := auth.uid();
  saved aurum_private.orders%rowtype;
begin
  if actor is null or not aurum_private.is_staff() then
    raise exception using errcode = '42501', message = 'Acceso restringido al personal.';
  end if;

  -- Un reintento devuelve el pedido original incluso si cambió el borrador.
  select * into saved from aurum_private.orders
    where created_by = actor and request_id = p_request_id;
  if not found then
    insert into aurum_private.orders (created_by, request_id, beverage, quantity)
      values (actor, p_request_id, p_beverage, p_quantity)
      on conflict (created_by, request_id) do nothing
      returning * into saved;
    if not found then
      select * into strict saved from aurum_private.orders
        where created_by = actor and request_id = p_request_id;
    end if;
  end if;
  return to_jsonb(saved) - 'created_by' - 'request_id';
end;
$$;

create function aurum_private.process_order(p_action text, p_key uuid)
returns jsonb
language plpgsql security definer set search_path = ''
as $$
declare
  saved aurum_private.orders%rowtype;
  result_code text;
begin
  if auth.uid() is null or not aurum_private.is_staff() then
    raise exception using errcode = '42501', message = 'Acceso restringido al personal.';
  end if;

  case p_action
    when 'ready' then
      select * into saved from aurum_private.orders where id = p_key for update;
    when 'scan' then
      select * into saved from aurum_private.orders where token = p_key;
    when 'deliver' then
      select * into saved from aurum_private.orders where token = p_key for update;
    else
      raise exception using errcode = '22023', message = 'Acción inválida.';
  end case;

  if saved.id is null then
    return jsonb_build_object('resultado', 'desconocido');
  end if;

  if p_action = 'ready' then
    result_code := 'ya_listo';
    if saved.ready_at is null then
      update aurum_private.orders set ready_at = greatest(clock_timestamp(), saved.created_at)
        where id = saved.id returning * into saved;
      result_code := 'listo';
    end if;
  elsif saved.ready_at is null then
    return jsonb_build_object('resultado', 'aun_no_listo');
  elsif saved.delivered_at is not null then
    result_code := 'ya_entregado';
  elsif p_action = 'deliver' then
    update aurum_private.orders set delivered_at = greatest(clock_timestamp(), saved.ready_at)
      where id = saved.id returning * into saved;
    result_code := 'entregado';
  else
    result_code := 'qr_valido';
  end if;

  return jsonb_build_object(
    'resultado', result_code,
    'pedido', to_jsonb(saved) - 'token' - 'created_by' - 'request_id'
  );
end;
$$;

-- Entradas públicas de privilegios invocador, accesibles solo con JWT autenticado.
create function public.aurum_register(p_request_id uuid, p_beverage text, p_quantity integer)
returns jsonb
language sql security invoker set search_path = ''
as $$ select aurum_private.register_order(p_request_id, p_beverage, p_quantity); $$;

create function public.aurum_process(p_action text, p_key uuid)
returns jsonb
language sql security invoker set search_path = ''
as $$ select aurum_private.process_order(p_action, p_key); $$;

create function public.aurum_list()
returns table (
  id uuid, beverage text, quantity integer,
  created_at timestamptz, ready_at timestamptz, delivered_at timestamptz,
  seconds_to_ready numeric, seconds_to_delivery numeric
)
language sql stable security invoker set search_path = ''
as $$
  select o.id, o.beverage, o.quantity, o.created_at, o.ready_at, o.delivered_at,
    extract(epoch from o.ready_at - o.created_at),
    extract(epoch from o.delivered_at - o.created_at)
  from aurum_private.orders as o
  order by o.created_at desc, o.id desc
  limit 100;
$$;

revoke all on function
  aurum_private.is_staff(),
  aurum_private.register_order(uuid, text, integer),
  aurum_private.process_order(text, uuid),
  public.aurum_register(uuid, text, integer),
  public.aurum_process(text, uuid),
  public.aurum_list()
from public, anon, authenticated, service_role;

grant execute on function
  aurum_private.is_staff(),
  aurum_private.register_order(uuid, text, integer),
  aurum_private.process_order(text, uuid),
  public.aurum_register(uuid, text, integer),
  public.aurum_process(text, uuid),
  public.aurum_list()
to authenticated;

commit;
