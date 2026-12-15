---
title: "Panel 1.12.0 Release"
date: "2026-12-22" # TODO(Philipp): set to the date 1.12.0 final is published
description: "Panel 1.12 and panel-material-ui 0.18: URL routing for multi-page apps, new Material components, a queued chat and leaner reactive apps"
author: "Philipp Rudiger"
categories: [release, panel]
image: "images/routing_list.png" # TODO(Philipp): pick or make the lead image
aliases:
  - ../../panel_1.12.html
---

<img src="./images/routing_list.png" width="100%"></img>

## What is Panel?

[Panel](https://panel.holoviz.org/) is an open-source Python library for building tools, dashboards and complex applications entirely in Python. It comes with the PyData ecosystem, advanced data tables and much more built in, and offers both high-level reactive APIs and lower-level callback-based APIs, so you can put together an exploratory app in a few lines or develop a multi-page application with rich interactivity. Panel is a member of the [HoloViz](https://holoviz.org) ecosystem, alongside a suite of tools designed for data exploration.

## New Release!

We are happy to announce the 1.12.0 release of Panel, together with [panel-material-ui](https://panel-material-ui.holoviz.org/) 0.18, which provides the Material components behind `pn.ui`. Panel 1.11 was about making apps faster; this release is about building larger ones. A multi-page app can now keep the page it shows in the URL path, so pages can be bookmarked, reloaded and navigated with the browser's Back and Forward buttons, and panel-material-ui adds the pieces such an app needs: a navigation rail, a rich client-side table, a command palette and a `Traceback` that Panel now uses for its own errors. `ChatInterface` lets users keep typing while a response is still streaming, and apps built from many bound functions and reactive expressions use much less memory, with no watchers left behind when a view is replaced.

Many thanks to the contributors to this release, and a special welcome to everyone contributing to Panel for the first time (marked with a 🎉): @philippjfr, @hoxbro, @Adithya6721, @AaryanRS, @chiruu12, @JoeyTan21, @TheoMathurin, @abdullahbukhari006 🎉, @chetansoni1569 🎉, @dineshjingar2001 🎉, @FrustratedBoy420 🎉, @goul4rt 🎉, @khushalx 🎉, @MahnoorAhmed999 🎉, @MohamedO6 🎉, @riturajthakur1 🎉, @varun1006 🎉 and @Vishaltripathi1603 🎉. panel-material-ui 0.18 was built by @philippjfr, @YashAnand69 and @prabhushreyas.

<!-- TODO(Philipp): recheck both contributor lists against the final release notes. -->

<hr>

If you're using [Anaconda](https://www.anaconda.com/downloads), you can install the latest version of Panel with `conda install panel`. If you prefer pip, use `pip install panel`. To get the new Material components too, upgrade them together, e.g. `pip install -U panel panel-material-ui`. Panel 1.12 now requires param 2.5 or later and works with panel-material-ui 0.16.6 up to 0.18.

<hr>

## Multi-page apps with URL routing

Until now `pn.state.location.sync` only covered the query string, so an app served on `/app` could not be reloaded from `/app/customers/globex`, and Back and Forward changed the URL without updating the app. Panel 1.12 adds **`Location.sync_path`**, which maps parameters onto the path below the route the app is served on ([#9209](https://github.com/holoviz/panel/pull/9209)). Each change adds an entry to the browser history (or replaces the current one with `replace=True`), Back and Forward update the parameters, and a reload restores them. `Location.navigate` moves to another page of the app as a single history entry, and `Location.url` builds links that respect a server prefix or a proxy. For a reload to find the app again, serve it on the paths below its route with `panel serve app.py --subpaths`, or `pn.serve(app, subpaths=True)`.

Here is a small customer app built with the new [`NavigationRail`](https://panel-material-ui.holoviz.org/reference/menus/NavigationRail.html) and [`Table`](https://panel-material-ui.holoviz.org/reference/panes/Table.html) from panel-material-ui 0.18. The rail switches between views, and clicking a row opens the customer's page at `/routing/customers/<id>`:

```python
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
```

Save it as `routing.py` and run `panel serve routing.py --subpaths`. The list is at the top of this post; clicking Globex shows its page, and reloading `/routing/customers/globex` or pressing Back works as you would expect:

<img src="./images/routing_detail.png" width="80%"></img>

*The customer page after clicking a row, at `/routing/customers/globex`.*

A path the route does not match, or with a value a parameter rejects, sets the response status to 404 while the app still renders, so it can show its own not-found page. `Location.navigating` tells a Back or Forward navigation apart from a change the app made, for example to protect unsaved changes. Parameters that hold files, such as a pane's `object` or the `file` of a `FileDownload`, can no longer be synced with the URL ([#9292](https://github.com/holoviz/panel/pull/9292)). The new [multi-page apps guide](https://panel.holoviz.org/en/docs/latest/how_to/state/multipage.html) and [tutorial](https://panel.holoviz.org/en/docs/latest/tutorials/intermediate/build_multipage_app.html) cover routing in more depth ([#9249](https://github.com/holoviz/panel/pull/9249)), and new tutorials on [adding authentication](https://panel.holoviz.org/en/docs/latest/tutorials/intermediate/add_authentication.html) and [deploying an app](https://panel.holoviz.org/en/docs/latest/tutorials/intermediate/deploy_your_app.html) take it from there to a server ([#9247](https://github.com/holoviz/panel/pull/9247)).

## panel-material-ui 0.18

[panel-material-ui 0.18](https://panel-material-ui.holoviz.org/releases.html) adds four components, all available from `pn.ui`:

* [`NavigationRail`](https://panel-material-ui.holoviz.org/reference/menus/NavigationRail.html) shows an app's top-level destinations as a Material 3 rail with badges, sections and per-destination menus. It is made for `Page(rail=...)`, where it can be collapsed to give its width back to the page (Ctrl/Cmd+\\), and it moves into the menu drawer on small screens.
* [`Table`](https://panel-material-ui.holoviz.org/reference/panes/Table.html) is a client-side table pane for up to a few thousand rows, with search, sorting, paging and selection in the browser and rich cells: chips, avatars, status dots, switches, editable tags, links, buttons, a per-row action menu and any Panel component. It accepts records or any DataFrame supported by Narwhals, and Python checks every action, edit and selection from the browser against the current rows. For large or editable data, `Tabulator` remains the table to use.
* [`CommandPalette`](https://panel-material-ui.holoviz.org/reference/menus/CommandPalette.html) opens a `⌘K` / `Ctrl+K` dialog with fuzzy search over grouped commands, and dispatches application keyboard shortcuts to Python.
* [`Traceback`](https://panel-material-ui.holoviz.org/reference/panes/Traceback.html) shows an exception as an error alert with a collapsible, copyable traceback. More on it below.

`RadioBoxGroup` and `CheckBoxGroup` gain a `card` variant for selectable option cards, and `Page` gained a few things multi-page apps need: its title and favicon update live, `Page.pending` shows a progress bar while the app loads the next view, and layouts keep their height while new children render, so swapping a view no longer makes the page jump. `Dialog` focuses its first field and runs its `primary_action` on Enter, and a temporary `Drawer` with `inline=True` can now cover just its parent container. You can also compile your own `MaterialUIComponent` against panel-material-ui's copy of React and Material UI, so the bundle contains only your code and follows the page's theme; a small component went from 263 kB to 2.5 kB ([#9230](https://github.com/holoviz/panel/pull/9230), [panel-material-ui#870](https://github.com/panel-extensions/panel-material-ui/pull/870)).

### Tabulator as a Material data grid

With panel-material-ui 0.18 installed, Panel's `Tabulator` looks like a Material UI data grid: outlined, with Material checkboxes, inputs and menus for filters and editors, and an icon pager, in light and dark mode. Panel 1.12 added what that needed, and it applies to every design ([#9232](https://github.com/holoviz/panel/pull/9232), [#9233](https://github.com/holoviz/panel/pull/9233), [#9313](https://github.com/holoviz/panel/pull/9313)): boolean columns render as ticks, `page_size_options` adds a page size selector, a paginated table always shows a `1–5 of 12` counter, and a `placeholder` is shown when the table has no rows. `Tabulator` is also updated to 6.7.1.

```python
import pandas as pd
import panel as pn

pn.extension('tabulator')

df = pd.DataFrame({
    'station': ['Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Foxtrot', 'Golf', 'Hotel', 'India', 'Juliett', 'Kilo', 'Lima'],
    'region': ['North', 'South', 'North', 'East', 'West', 'South', 'East', 'West', 'North', 'South', 'East', 'West'],
    'output_mw': [12.4, 8.1, 15.0, 9.7, 11.2, 6.3, 14.1, 7.8, 10.5, 13.3, 5.9, 9.2],
    'online': [True, True, False, True, True, False, True, True, False, True, True, True],
})

table = pn.ui.Tabulator(
    df,
    pagination='local',
    page_size=5,
    page_size_options=[5, 10, 25],
    selectable='checkbox',
    show_index=False,
    sizing_mode='stretch_width',
)

pn.ui.Page(title='Stations', main=[table]).servable()
```

<img src="./images/tabulator_material.png" width="80%"></img>

*`Tabulator` under panel-material-ui 0.18, with one row selected, ticks for the boolean column and the page size selector and counter in the footer.*

`theme_classes` adds `pmui-compact` and `pmui-comfortable` densities and a few other variants; the [Style Tabulator Tables](https://panel-material-ui.holoviz.org/how_to/style_tabulator.html) guide lists them.

## Keep typing while the assistant answers

A `ChatFeed` used to give you two choices while its callback was running: block new messages, or, with `adaptive=True`, cancel the response and start over. The new `when_busy` parameter adds a third, `"queue"` ([#9288](https://github.com/holoviz/panel/pull/9288)). Messages sent in the meantime wait above the input and are sent once the response finishes, merged into a single turn unless you set `merge_queued=False`. With panel-material-ui 0.18 they can be edited or removed while they wait, and the up arrow in an empty input recalls earlier messages ([panel-material-ui#890](https://github.com/panel-extensions/panel-material-ui/pull/890), [panel-material-ui#891](https://github.com/panel-extensions/panel-material-ui/pull/891)).

```python
import asyncio

import panel as pn

pn.extension()


async def respond(contents, user, instance):
    await asyncio.sleep(5)
    return f'You said: {contents}'


chat = pn.ui.ChatInterface(callback=respond, when_busy='queue')

pn.ui.Page(title='Queued messages', main=[chat]).servable()
```

<img src="./images/chat_queue.png" width="80%"></img>

*Two follow-up questions queued while the first one is answered.*

`when_busy="interrupt"` is the new name for `adaptive=True`, which keeps working. If the user stops a response, the queue is kept and goes out with their next message, since stopping usually means they want to change course.

## Errors and code that follow the design

Panel shows errors in a few places of its own: the page of an app that failed to start, the autoreload error and exceptions raised in `ChatFeed` and `ChatStep` callbacks. Those used to be classic `Alert`s even in a `pn.ui` app. Panel 1.12 adds **design roles**, a way for a design to provide a component for a purpose, and errors go through the first one, `traceback` ([#9254](https://github.com/holoviz/panel/pull/9254)). Under the Material design you now get panel-material-ui's `Traceback`, with the details collapsed and a copy button; classic designs show exactly what they did before.

<img src="./images/traceback.png" width="80%"></img>

*A `ChatInterface` callback that raised, shown with `Traceback` in a `pn.ui.Page`.*

`Markdown` code blocks always used Panel's dark Palenight palette, even on a light page. The new `code_theme` parameter accepts a named theme with a light and a dark palette (`github`, `gruvbox`, `paraiso`, `solarized`, `stata`), any Pygments style or a `(light, dark)` pair, and named themes follow the page's color scheme, including panel-material-ui's theme toggle ([#9255](https://github.com/holoviz/panel/pull/9255)). `CodeEditor` accepts the same `code_theme`, so an editor matches a highlighted code block next to it ([#9269](https://github.com/holoviz/panel/pull/9269)). Set `pn.pane.Markdown.param.code_theme.default = 'github'` to apply one app-wide. `Tqdm` also follows the session's design now, and is readable in a dark Material `Page` ([#9253](https://github.com/holoviz/panel/pull/9253)).

## Leaner reactive apps, with Param 2.6

Apps that display many bound functions or reactive expressions paid for every displayed function with a watcher on each parameter upstream of it, and replacing a view did not always let go of the old one. Panel 1.12 fixes both:

* Panes and `refs=` now subscribe to a reactive expression directly instead of to every parameter upstream of it ([#9326](https://github.com/holoviz/panel/pull/9326)). Together with the reader graph in Param 2.6 ([param#1297](https://github.com/holoviz/param/pull/1297)), a test app with 1,160 chained cells went from 104,199 watchers on its source parameters to 1,160, and from 296 MB to 111 MB.
* A bound pane that is replaced or removed now releases its dependency watchers once it is garbage collected, so changing a parameter no longer reruns every view that has been discarded ([#9324](https://github.com/holoviz/panel/pull/9324)). The same applies to `refs=`, HoloViews dimension widgets and `Tabulator` filters.
* When a bound function returns a result of the same Python type as before, Panel updates the pane it already has instead of selecting a new one, which cut updating 1,160 bound strings from 307 ms to 199 ms ([#9327](https://github.com/holoviz/panel/pull/9327)). See the upgrade notes below for the one case where this changes the output.
* Removing a component from a large page no longer recomputes the whole Bokeh document. On the Material dashboard from the 1.11 benchmarks, removing an item from a 500 row feed went from 41 ms to 1.9 ms ([#9224](https://github.com/holoviz/panel/pull/9224)).
* When many `ReactComponent`s mount at once, such as panel-material-ui widgets in a large layout, they now mount in batches instead of one per frame ([#9187](https://github.com/holoviz/panel/pull/9187)).

You get the watcher and memory savings in full with [Param 2.6](https://param.holoviz.org/releases.html), which we are releasing separately <!-- TODO(Philipp): 2.6.0b1 is out now; update once 2.6.0 final is released -->; Panel 1.12 falls back to the previous behaviour with Param 2.5. Param 2.6 also adds `rx.redefine`, which changes what a reactive expression computes without rebuilding anything that reads it ([param#1276](https://github.com/holoviz/param/pull/1276)):

```python
import param

x = param.rx(2)
y = x * 10
y.rx.redefine(lambda old: old + 1)
print(y.rx.value)  # 21
x.rx.value = 3
print(y.rx.value)  # 31
```

## Other improvements

* `CodeEditor` gained `focus()`, `goto()`, a two-way `cursor`, undoable `replace()` edits, completions from a list or a Python function and `run` and `format` keyboard shortcuts ([#9323](https://github.com/holoviz/panel/pull/9323)).
* `Tabs` and `Accordion` have a public `labels` property to read and set their titles ([#9212](https://github.com/holoviz/panel/pull/9212)).
* `panel compile` can leave imports to the import map with `_esm_externals`, so an extension can compile against the React of another extension's bundle ([#9230](https://github.com/holoviz/panel/pull/9230)).
* When one entry of a component's import map conflicts with a module already loaded, Panel now drops only that entry instead of the whole map ([#9290](https://github.com/holoviz/panel/pull/9290)).
* `panel serve` no longer imports every installed REST provider package for each app, which let one installed package change the design of unrelated apps ([#9261](https://github.com/holoviz/panel/pull/9261)).
* The `DeckGL` pane shows a message when WebGL is unavailable ([#9161](https://github.com/holoviz/panel/pull/9161)), and `Perspective` is updated to 5.12.0 ([#9251](https://github.com/holoviz/panel/pull/9251)).
* The `pn.ui` gallery has new sections for custom components and Panel extensions ([#9248](https://github.com/holoviz/panel/pull/9248), [#9286](https://github.com/holoviz/panel/pull/9286)).

The release also fixes around fifty bugs, among them `Perspective` updates sent while the viewer loads, `Styler` styles and filters on hierarchical `Tabulator` rows, `DatetimeRangePicker` bound updates, interactive Matplotlib at high device pixel ratios, and notifications that were not released when a session expired. The changelog below has the full list.

## Upgrading

A few changes may need your attention:

* When a bound function returns text after previously returning text, Panel keeps the same pane even if the new string is an image path or SVG. Return `pn.panel(result)` if you want the pane chosen by content on every call ([#9327](https://github.com/holoviz/panel/pull/9327)).
* `Tabulator` renders boolean columns without a formatter as a tick for `True` and nothing for `False`; pass `formatters={'col': {'type': 'plaintext'}}` to keep the text ([#9233](https://github.com/holoviz/panel/pull/9233)).
* `Tabulator.value` and `DataFrame.value` only accept DataFrames (pandas, Polars, PyArrow or any other eager frame Narwhals supports) and reject other values when they are set. This raises the minimum param version to 2.5 ([#9216](https://github.com/holoviz/panel/pull/9216)).
* Routes ending in `{name:path}` now also match their bare prefix, and such apps are matched after every other route. `state.rel_path` no longer changes when the URL path changes ([#9209](https://github.com/holoviz/panel/pull/9209)).
* `Location.sync` and `sync_path` raise a `ValueError` when asked to sync a parameter that holds a file, and skip such parameters when syncing a whole object ([#9292](https://github.com/holoviz/panel/pull/9292)).
* In panel-material-ui 0.18, labelled outlined widgets reserve room for their floating label and are 4px taller with the default margin, `Dialog`, `Popup` and `Backdrop` no longer take space in the layout they are declared in, and a column `FlexBox` is as tall as its contents instead of stretching; pass `sizing_mode="stretch_height"` to get the old behaviour back.

<!-- TODO(Philipp): link the 1.12 section of the upgrade guide once it exists. -->

## What comes next

We will keep working on what multi-page apps need, and Panel 2.0, where the Material components become the default, stays the larger goal. If you have questions or want to share what you built, join us on [Discourse](https://discourse.holoviz.org/) or [Discord](https://discord.gg/AXRHnJU6sP), and please report bugs and ideas on [GitHub](https://github.com/holoviz/panel/issues).

## Changelog

For the full list of changes, see the [Panel 1.12.0 changelog](https://github.com/holoviz/panel/releases/tag/v1.12.0) and the [panel-material-ui 0.18.0 release notes](https://panel-material-ui.holoviz.org/releases.html).

<!-- TODO(Philipp): paste the 1.12.0 section of doc/about/releases.md here once it is written, as in the 1.11 post. -->

The examples in this post were run with Panel 1.12.0rc4, panel-material-ui 0.18.0rc9 and Param 2.6.0b1, and the screenshots were taken with the script in the [`repro`](https://github.com/holoviz-dev/blog/tree/main/posts/panel_release_1.12/repro) folder next to this post.
