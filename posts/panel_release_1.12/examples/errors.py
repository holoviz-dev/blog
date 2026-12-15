import panel as pn

pn.extension()


def respond(contents, user, instance):
    rows = {'north': 120, 'south': 0}
    return f"Average order: {rows['north'] / rows['south']:.1f}"


chat = pn.ui.ChatInterface(callback=respond, callback_exception='verbose')

pn.ui.Page(title='Errors', main=[chat]).servable()
