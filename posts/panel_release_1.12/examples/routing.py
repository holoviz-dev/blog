import panel as pn
import param

pn.extension()

CUSTOMERS = [
    {'id': 'acme', 'name': 'Acme Corp', 'plan': 'Enterprise', 'seats': 120, 'renewal': '2027-03-01'},
    {'id': 'globex', 'name': 'Globex', 'plan': 'Team', 'seats': 18, 'renewal': '2027-01-15'},
    {'id': 'initech', 'name': 'Initech', 'plan': 'Team', 'seats': 25, 'renewal': '2026-12-31'},
    {'id': 'umbrella', 'name': 'Umbrella', 'plan': 'Enterprise', 'seats': 340, 'renewal': '2027-06-30'},
]
VIEWS = ['customers', 'settings']


class Route(param.Parameterized):
    view = param.Selector(objects=VIEWS)
    customer = param.String(default='')


route = Route()
pn.state.location.sync_path(route, '/{view}/{customer}')

rail = pn.ui.NavigationRail(
    items=[
        {'label': 'Customers', 'icon': 'group', 'badge': len(CUSTOMERS)},
        {'label': 'Settings', 'icon': 'settings'},
    ],
    active=VIEWS.index(route.view),
)
rail.param.watch(lambda e: route.param.update(view=VIEWS[e.new], customer=''), 'active')
route.param.watch(lambda e: rail.param.update(active=VIEWS.index(e.new)), 'view')

table = pn.ui.Table(
    CUSTOMERS,
    columns=[
        {'key': 'name', 'label': 'Customer', 'kind': 'person', 'width': '2fr'},
        {'key': 'plan', 'label': 'Plan', 'kind': 'chip'},
        {'key': 'seats', 'label': 'Seats', 'kind': 'number'},
        {'key': 'renewal', 'label': 'Renewal', 'kind': 'date'},
    ],
    row_key='id',
    clickable=True,
    searchable=True,
)
table.on_click(lambda customer: pn.state.location.navigate(f'/customers/{customer}'))


def page(view, customer):
    if view == 'settings':
        return pn.ui.Typography('Settings', variant='h5')
    record = next((c for c in CUSTOMERS if c['id'] == customer), None)
    if record is None:
        return table
    return pn.ui.Column(
        pn.ui.Breadcrumbs(items=[
            {'label': 'Customers', 'href': pn.state.location.url('/customers')},
            {'label': record['name']},
        ]),
        pn.ui.Typography(record['name'], variant='h5'),
        pn.ui.Typography(f"{record['plan']} plan, {record['seats']} seats, renews {record['renewal']}"),
    )


pn.ui.Page(
    title='Customers',
    rail=[rail],
    main=[pn.bind(page, route.param.view, route.param.customer)],
).servable()
