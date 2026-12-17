import panel as pn

pn.extension()

customers = [
    {'name': 'Acme Corp', 'plan': 'Enterprise', 'seats': 120},
    {'name': 'Globex', 'plan': 'Team', 'seats': 18},
    {'name': 'Initech', 'plan': 'Team', 'seats': 25},
    {'name': 'Umbrella', 'plan': 'Enterprise', 'seats': 340},
]
items = [
    {'label': 'All', 'icon': 'groups', 'badge': len(customers)},
    {'label': 'Team', 'icon': 'group'},
    {'label': 'Enterprise', 'icon': 'business'},
]
rail = pn.ui.NavigationRail(items=items, active=0)
palette = pn.ui.CommandPalette(items=items)
palette.on_click(lambda item: rail.param.update(active=items.index(item)))


def by_plan(active):
    if active == 0:
        return customers
    return [c for c in customers if c['plan'] == items[active]['label']]


table = pn.ui.Table(pn.bind(by_plan, rail.param.active), searchable=True, columns=[
    {'key': 'name', 'label': 'Customer', 'kind': 'person'},
    {'key': 'plan', 'label': 'Plan', 'kind': 'chip'},
    {'key': 'seats', 'label': 'Seats', 'kind': 'number'},
])
pn.ui.Page(
    title='Customers', header_color='paper', header=[palette], rail=[rail], main=[table],
).servable()
