import panel as pn
import param

pn.extension()
location = pn.state.location


def button(label, path):
    return pn.ui.Button(label=label, on_click=lambda event: location.navigate(path))


class Route(param.Parameterized):
    view = param.Selector(objects=['customers', 'settings'])
    customer = param.Selector(objects=['', 'globex'])

    @param.depends('view', 'customer')
    def page(self):
        if self.view == 'settings':
            return '## Settings'
        if self.customer:
            return '## Globex\nTeam plan, 18 seats'
        return '## Customers\nChoose a customer to see their plan.'


route = Route()
location.sync_path(route, '/{view}/{customer}')

pn.ui.Row(
    button('Customers', '/customers'),
    button('Globex', '/customers/globex'),
    button('Settings', '/settings'),
).servable()
pn.ui.Markdown(route.page).servable()
