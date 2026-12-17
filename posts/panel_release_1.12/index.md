---
title: "Panel 1.12.0 Release"
date: "2026-12-22" # TODO(Philipp): set to the date 1.12.0 final is published
description: "Bookmark pages in a Panel app, keep sessions on one server worker and offer code completions from Python with Panel 1.12."
author: "Philipp Rudiger"
categories: [release, panel]
image: "images/routing_list.png" # TODO(Philipp): pick or make the lead image
aliases:
  - ../../panel_1.12.html
---

<img src="./images/routing_list.png" alt="Customers table with a navigation rail for Customers and Settings." width="100%"></img>

## What is Panel?

[Panel](https://panel.holoviz.org/) is an open-source Python library for building interactive tools, dashboards and web applications. You can connect a widget to a Python function in a notebook and serve the same code as a web app. Panel is part of [HoloViz](https://holoviz.org).

## New Release!

We are happy to announce Panel 1.12.0 and [panel-material-ui](https://panel-material-ui.holoviz.org/) 0.18! Suppose you want to show a colleague the details for Globex in the app above. Instead of sending them a link to the app and telling them which row to click, you can now **send them a link to Globex**. They can reload the page, bookmark it and use Back and Forward to retrace their steps.

We've also changed how Panel routes sessions when you run multiple server processes, and fixed cases where two callbacks running at once could interfere with each other. In a chat app, you can now queue follow-up questions while the first answer is still streaming.

Many thanks to @philippjfr, @hoxbro, @Adithya6721, @AaryanRS, @chetansoni1569, @chiruu12, @JoeyTan21 and @TheoMathurin, and a special welcome to our first-time Panel contributors 🎉 @abdullahbukhari006, @dineshjingar2001, @Evaloric-ZA, @FrustratedBoy420, @goul4rt, @khushalx, @MahnoorAhmed999, @MohamedO6, @riturajthakur1, @varun1006 and @Vishaltripathi1603. Thanks also to @philippjfr, @YashAnand69 and @prabhushreyas for their contributions to panel-material-ui 0.18.

<!-- TODO(Philipp): recheck both contributor lists against the final release notes. -->

<hr>

Install Panel with `conda install panel` or `pip install panel`. To try all the examples below, including the Material components and the new reactive features in Param, use `pip install -U panel panel-material-ui param pandas`. Panel 1.12 requires Param 2.5 or later and supports panel-material-ui 0.16.6 through 0.18.x. We tested the examples with development builds of Panel 1.12 and Param 2.6 and with panel-material-ui 0.18.0rc10.

<hr>

## Multi-page apps with URL routing

Until now, `pn.state.location.sync` could keep filters in the query string, but it couldn't put the page you were looking at in the URL path. **`Location.sync_path`** maps parameters to the part of the path below the app's route ([#9209](https://github.com/holoviz/panel/pull/9209)). In the example below, `/routing/customers/globex` sets `view` to `'customers'` and `customer` to `'globex'`. Changing either parameter updates the URL.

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

Save this as `routing.py` and run `panel serve routing.py --subpaths`. Without `--subpaths` the server only knows about `/routing`, so reloading a customer page would give you a 404. From Python, use `pn.serve(app, subpaths=True)`. Try clicking Globex, reloading the page and pressing Back to return to the list.

<img src="./images/routing_detail.png" alt="Globex customer page with a breadcrumb back to the customer list." width="80%"></img>

*The customer page after clicking a row, at `/routing/customers/globex`.*

`Location.navigate` updates the path and query in a single history entry. The breadcrumb uses `Location.url` to include the app's prefix in the link. For a setting that shouldn't add a history entry, such as a theme, pass `replace=True` to `sync` or `sync_path`. A watcher can check `location.navigating` to tell when the browser is applying a Back or Forward navigation.

Try opening `/routing/missing` in a new tab. Since `view` only accepts `customers` or `settings`, Panel returns a 404 but still renders the app. You can supply an `on_error` callback to show your own message. A `param.String` like `customer` accepts any ID, so it's up to the app to check whether the customer exists.

The [URL guide](https://panel.holoviz.org/en/docs/latest/how_to/state/url.html#sync-the-path) and [multi-page apps guide](https://panel.holoviz.org/en/docs/latest/how_to/state/multipage.html) cover the details. In the new [tutorial](https://panel.holoviz.org/en/docs/latest/tutorials/intermediate/build_multipage_app.html) you'll give each wind project its own page, with follow-ups on [authentication](https://panel.holoviz.org/en/docs/latest/tutorials/intermediate/add_authentication.html) and [deployment](https://panel.holoviz.org/en/docs/latest/tutorials/intermediate/deploy_your_app.html).

## Serving an app with multiple workers

With `panel serve routing.py --subpaths --num-procs 4`, one worker could serve the page and another could open its WebSocket. The second worker had no record of the session, so it could run your app a second time. Panel now routes connections for a session to **the same worker** by default, using the Bokeh session ID and a `panel_worker` cookie ([#9329](https://github.com/holoviz/panel/pull/9329)).

Multiple workers require POSIX. To use the previous shared socket, pass `--num-procs-mode shared`. Panel also falls back to shared mode if it handles TLS itself or listens on a Unix socket.

If a reverse proxy publishes `/dashboard` as `/site/report`, the prefix alone used to send you to `/site/dashboard` after login. With `--use-xheaders --use-forwarded-uri`, Panel uses `X-Forwarded-Uri` to return you to `/site/report` ([#9338](https://github.com/holoviz/panel/pull/9338)). Only enable these options behind a [trusted proxy](https://panel.holoviz.org/en/docs/latest/how_to/server/proxy.html#the-proxy-renames-an-app-path) that sets or strips the headers and that clients can't bypass.

## When callbacks overlap

<!-- TODO(Philipp): Recheck #9345 (worker context and schedule_task) and #9361 (URL history) before publication. -->

Two people editing a shared widget at nearly the same time could lose an edit, or a watcher could run in the wrong session. The widget's value is still shared, but Panel now queues the edits separately for each session ([#9348](https://github.com/holoviz/panel/pull/9348)). And if a slow bound function finishes after a newer call, its result no longer replaces the newer one ([#9350](https://github.com/holoviz/panel/pull/9350)).

We found a number of these problems while testing on **free-threaded Python**. They can also affect apps using a thread pool on regular Python. Panel now initializes session state once and coordinates `pn.state.onload` callbacks so it doesn't mark the page as loaded while a callback is still running ([#9343](https://github.com/holoviz/panel/pull/9343)). When workers overlap in `pn.io.hold()`, the document stays on hold until the last worker leaves ([#9347](https://github.com/holoviz/panel/pull/9347)).

Custom `pn.cache` hash functions now apply only to the call that supplied them, and concurrent cache misses respect `max_items` ([#9344](https://github.com/holoviz/panel/pull/9344)). A shared component picks up the design of the page rendering it, and two notebooks running at once keep their `display()` output separate. PNG exports take turns using the shared browser ([#9349](https://github.com/holoviz/panel/pull/9349), [#9351](https://github.com/holoviz/panel/pull/9351)).

Param 2.6 also protects watcher registration and changes to references across threads. One thread can now batch or discard events without swallowing another thread's notifications, and `edit_constant(obj)` only allows writes to that object in the thread and task that opened the block ([param#1268](https://github.com/holoviz/param/pull/1268), [param#1269](https://github.com/holoviz/param/pull/1269), [param#1270](https://github.com/holoviz/param/pull/1270), [param#1266](https://github.com/holoviz/param/pull/1266)).

## panel-material-ui 0.18

[panel-material-ui 0.18](https://panel-material-ui.holoviz.org/releases.html) adds four components, all available from `pn.ui`:

* [`NavigationRail`](https://panel-material-ui.holoviz.org/reference/menus/NavigationRail.html) shows an app's top-level destinations as a Material 3 rail with badges, sections and per-destination menus. It is made for `Page(rail=...)`, where it can be collapsed to give its width back to the page (Ctrl/Cmd+\\), and it moves into the menu drawer on small screens.
* [`Table`](https://panel-material-ui.holoviz.org/reference/panes/Table.html) handles search, sorting, paging and selection in the browser for up to a few thousand rows. Cells can contain anything from a chip or avatar to a Panel component. Pass a list of records or a DataFrame supported by Narwhals. For larger datasets or a full spreadsheet editor, use `Tabulator`.
* [`CommandPalette`](https://panel-material-ui.holoviz.org/reference/menus/CommandPalette.html) opens a `⌘K` / `Ctrl+K` dialog with fuzzy search over grouped commands, and dispatches application keyboard shortcuts to Python.
* [`Traceback`](https://panel-material-ui.holoviz.org/reference/panes/Traceback.html) shows an exception as an error alert with a collapsible, copyable traceback. More on it below.

`Page.pending` shows a progress bar while the next view loads. You can update the title and favicon as you navigate, and layouts keep their height while the new children render. `NestedBreadcrumbs` can now search long menus and `compact_below` lets a button hide its label when a toolbar gets too narrow ([panel-material-ui#896](https://github.com/panel-extensions/panel-material-ui/pull/896), [panel-material-ui#902](https://github.com/panel-extensions/panel-material-ui/pull/902)).

`RadioBoxGroup` and `CheckBoxGroup` have a `card` variant. A `Dialog` focuses its first field and runs its `primary_action` on Enter, and a temporary `Drawer` with `inline=True` can cover just its parent container.

## Perspective 5.12 and Tabulator 6.7.1

The `Perspective` pane moves from 3.8 to 5.12.0, with WebGL charts and new box, density and map plots ([#9251](https://github.com/holoviz/panel/pull/9251)). The browser migrates older chart configurations, and the `d3_*` plugin names still work. Unless you set `theme` yourself, the pane follows `pn.config.theme`. The `editable` and `selectable` options work again.

With panel-material-ui 0.18, `pn.ui.Tabulator` looks like a Material data grid, down to the checkboxes, filters and pager. In every design, boolean columns now show ticks, headers line up with their columns and `placeholder` sets the message for an empty table. Paginated tables show a row counter, and `page_size_options` lets you choose how many rows to show ([#9235](https://github.com/holoviz/panel/pull/9235), [#9232](https://github.com/holoviz/panel/pull/9232), [#9233](https://github.com/holoviz/panel/pull/9233), [#9313](https://github.com/holoviz/panel/pull/9313)).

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

<img src="./images/tabulator_material.png" alt="Stations table with Bravo selected and five of twelve rows visible." width="80%"></img>

*`Tabulator` under panel-material-ui 0.18, with one row selected, ticks for the boolean column and the page size selector and counter in the footer.*

`theme_classes` adds `pmui-compact` and `pmui-comfortable` densities and a few other variants; the [Style Tabulator Tables](https://panel-material-ui.holoviz.org/how_to/style_tabulator.html) guide lists them.

## Keep typing while the assistant answers

While a `ChatFeed` callback was running, you could block new messages or cancel the response and start over. Set `when_busy="queue"` to let people send follow-ups without interrupting the answer ([#9288](https://github.com/holoviz/panel/pull/9288)). The messages wait above the input and go out together when the answer finishes. Set `merge_queued=False` for a separate answer to each one.

In panel-material-ui 0.18 you can edit or remove a message while it waits. Pressing the up arrow in an empty input recalls earlier messages ([panel-material-ui#890](https://github.com/panel-extensions/panel-material-ui/pull/890), [panel-material-ui#891](https://github.com/panel-extensions/panel-material-ui/pull/891)).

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

<img src="./images/chat_queue.png" alt="Two follow-up messages waiting above the chat input." width="80%"></img>

*Two follow-up questions queued while the first one is answered.*

If you stop a response, the queue goes out with your next message. To interrupt the current response whenever a new message arrives, use `when_busy="interrupt"`. The old spelling, `adaptive=True`, still works.

## Errors that follow the design

Even in a `pn.ui` app, Panel used to show a classic `Alert` when an app failed to load or a chat callback raised an exception. Designs can now choose which component to use for a particular role. The first role, `traceback`, lets the Material design show the error with a copy button and the details collapsed ([#9254](https://github.com/holoviz/panel/pull/9254)).

<img src="./images/traceback.png" alt="A ZeroDivisionError in chat with a button to expand the traceback." width="80%"></img>

*A division by zero in a chat callback, shown with the Material `Traceback` component.*

## Code themes and completions

A highlighted code block used to have a dark background even on a light page. Now you can give `Markdown` and `CodeEditor` the same `code_theme` and both will follow the page's light and dark modes ([#9255](https://github.com/holoviz/panel/pull/9255), [#9269](https://github.com/holoviz/panel/pull/9269)).

<img src="./images/code_theme_1.12.png" alt="GitHub and Solarized syntax highlighting side by side, with light palettes above and dark palettes below." width="100%">

*Each pair shows the same Python code in a Markdown block and a CodeEditor.*

The presets are `github`, `gruvbox`, `paraiso`, `solarized` and `stata`. You can also use one Pygments style for both modes or pass a `(light, dark)` pair. In a Material `Page`, set `theme_config={'code': 'solarized'}` to theme code blocks throughout the page ([panel-material-ui#888](https://github.com/panel-extensions/panel-material-ui/pull/888)).

You can now supply **completions** to `CodeEditor` from a list or a Python function that takes the prefix at the cursor. For example, type a space and then `out` after `SELECT` to complete a column name from the stations table:

```python
import panel as pn

pn.extension('codeeditor')

query = 'SELECT'
editor = pn.ui.CodeEditor(
    value=query, language='sql', cursor=(0, len(query)), code_theme='github',
    completions=['station', 'region', 'output_mw', 'online'],
)
example = pn.pane.Markdown('```sql\nSELECT output_mw FROM stations\n```', code_theme='github')
pn.ui.Page(title='Queries', main=[example, editor]).servable()
```

The editor also has `focus()`, `goto()` and a two-way `cursor`. You can bind shortcuts to `run` and `format` and use `replace()` to make an edit the user can undo ([#9323](https://github.com/holoviz/panel/pull/9323), [#9332](https://github.com/holoviz/panel/pull/9332)).

## Leaner reactive apps, with Param 2.6

Displaying a reactive expression used to add a watcher to every parameter it depended on. If ten views displayed the same calculation, each input to that calculation got ten more watchers.

With [Param 2.6](https://param.holoviz.org/releases.html), each expression watches just its direct inputs. Panel panes and `refs=` subscribe to the expression itself ([#9326](https://github.com/holoviz/panel/pull/9326), [param#1297](https://github.com/holoviz/param/pull/1297)). With Param 2.5, Panel still watches the source parameters.

<!-- TODO(Philipp): Insert the 1.11 vs 1.12 benchmark results here once the rerun with Param 2.6 is complete. -->

When you replace a view and nothing else holds on to it, Panel now releases its watchers. Changing a filter no longer reruns all the views you've discarded ([#9324](https://github.com/holoviz/panel/pull/9324)). Removing a component from a large page also avoids recomputing the whole Bokeh document ([#9224](https://github.com/holoviz/panel/pull/9224)).

We're releasing Param 2.6 separately. <!-- TODO(Philipp): 2.6.0b1 is out now; update once 2.6.0 final is released --> You can use its new `rx.redefine` to change a calculation without rebuilding the expressions that depend on it ([param#1276](https://github.com/holoviz/param/pull/1276)). Here we add one to `y` after defining `total`:

```python
import param

x = param.rx(2)
y = x * 10
total = y * 2
print(total.rx.value)  # 40
y.rx.redefine(lambda old: old + 1)
print(total.rx.value)  # 42
x.rx.value = 3
print(total.rx.value)  # 62
```

## Other improvements

* `@param.depends(..., watch=True)` now watches reactive expressions and bound functions, and `expr.rx.dependencies` lists the parameters an expression depends on ([param#1281](https://github.com/holoviz/param/pull/1281), [param#1283](https://github.com/holoviz/param/pull/1283)).
* Calling `pn.extension()` in every session no longer adds duplicate extensions. Panel also generates signatures for component classes defined by extension hooks or between calls ([#9319](https://github.com/holoviz/panel/pull/9319)).
* `Tabs` and `Accordion` have a public `labels` property to read and set their titles ([#9212](https://github.com/holoviz/panel/pull/9212)).
* `panel compile` can leave imports listed in `_esm_externals` to the import map. A custom `MaterialUIComponent` can share panel-material-ui's React and Material UI instead of bundling its own copies ([#9230](https://github.com/holoviz/panel/pull/9230), [panel-material-ui#870](https://github.com/panel-extensions/panel-material-ui/pull/870)).
* When one entry of a component's import map conflicts with a module already loaded, Panel now drops only that entry instead of the whole map ([#9290](https://github.com/holoviz/panel/pull/9290)).
* `panel serve` no longer imports every installed REST provider package for each app, which let one installed package change the design of unrelated apps ([#9261](https://github.com/holoviz/panel/pull/9261)).
* The `DeckGL` pane shows a message when WebGL is unavailable ([#9161](https://github.com/holoviz/panel/pull/9161)), and `Tqdm` follows the session's design and theme ([#9253](https://github.com/holoviz/panel/pull/9253)).
* The main gallery shows `pn.ui` examples with links to their classic counterparts. We've also added sections for custom components and Panel extensions ([#9334](https://github.com/holoviz/panel/pull/9334), [#9248](https://github.com/holoviz/panel/pull/9248), [#9286](https://github.com/holoviz/panel/pull/9286)).

We've fixed updates that arrived while a `Perspective` viewer was loading, `Styler` styles and filters on hierarchical `Tabulator` rows, and blurry interactive Matplotlib plots on high-resolution screens.

## Upgrading

A few changes may need your attention:

* `pn.state.block_expiration()` and `unblock_expiration()` now affect only the current session. If you need to keep several sessions alive, call them in each session ([#9347](https://github.com/holoviz/panel/pull/9347)).
* `Tabulator` renders boolean columns without a formatter as a tick for `True` and nothing for `False`; pass `formatters={'col': {'type': 'plaintext'}}` to keep the text ([#9233](https://github.com/holoviz/panel/pull/9233)).
* `Tabulator.value` and `DataFrame.value` now reject invalid inputs as soon as you assign them. Use `None` or an eager DataFrame supported by Narwhals, such as a pandas or Polars DataFrame or a PyArrow table ([#9216](https://github.com/holoviz/panel/pull/9216)).
* Routes ending in `{name:path}` now also match their bare prefix and take lower priority than other routes. With `--subpaths`, check the full path in `authorize_callback`, including pages below the app route. `pn.state.rel_path` no longer changes when the URL path changes ([#9209](https://github.com/holoviz/panel/pull/9209)).
* `Location.sync` and `sync_path` raise a `ValueError` when asked to sync a parameter that holds a file, and skip such parameters when syncing a whole object ([#9292](https://github.com/holoviz/panel/pull/9292)).
* In panel-material-ui 0.18, outlined widgets with floating labels are 4px taller with the default margin. `Dialog`, `Popup` and `Backdrop` no longer take up space in their parent layout. A column `FlexBox` now fits its contents unless you ask it to stretch with `sizing_mode="stretch_height"`.

<!-- TODO(Philipp): link the 1.12 section of the upgrade guide once it exists. -->

## What comes next

We will keep working on what multi-page apps need, and Panel 2.0, where the Material components become the default, stays the larger goal. If you have questions or want to share what you built, join us on [Discourse](https://discourse.holoviz.org/) or [Discord](https://discord.gg/AXRHnJU6sP), and please report bugs and ideas on [GitHub](https://github.com/holoviz/panel/issues).

## Changelog

For the full list of changes, see the [Panel 1.12.0 changelog](https://github.com/holoviz/panel/releases/tag/v1.12.0) and the [panel-material-ui 0.18.0 release notes](https://panel-material-ui.holoviz.org/releases.html).

<!-- TODO(Philipp): paste the 1.12.0 section of doc/about/releases.md here once it is written, as in the 1.11 post. -->

You can find the [example apps and screenshot script](https://github.com/holoviz-dev/blog/tree/main/posts/panel_release_1.12/examples) alongside this post.
