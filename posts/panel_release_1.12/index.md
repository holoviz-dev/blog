---
title: "Panel 1.12.0 Release"
date: "2026-12-21"
description: "Bookmark pages in a Panel app, keep sessions on one server worker and offer code completions from Python with Panel 1.12."
author: "Philipp Rudiger"
categories: [release, panel]
image: "images/collage_1.12.png"
aliases:
  - ../../panel_1.12.html
---

<img src="./images/collage_1.12.png" alt="Panel 1.12: a command palette for navigating to a customer URL, SQL completions, two queued chat messages and an expanded traceback." width="100%"></img>

## What is Panel?

[Panel](https://panel.holoviz.org/) is an open-source Python library for building interactive tools, dashboards and web applications. You can connect a widget to a Python function in a notebook and serve the same code as a web app. Panel is part of [HoloViz](https://holoviz.org).

## New Release!

We are happy to announce Panel 1.12.0 and [panel-material-ui](https://panel-material-ui.holoviz.org/) 0.18! In Panel 1.12 you can send a colleague a link straight to Globex's page in your app. They can bookmark it, reload it and use Back and Forward to retrace their steps.

We've also changed how Panel routes sessions when you run multiple server processes, and fixed cases where two callbacks running at once could interfere with each other. In a chat app, you can now queue follow-up questions while the first answer is still streaming.

Many thanks to @philippjfr, @hoxbro, @Adithya6721, @AaryanRS, @chetansoni1569, @chiruu12, @JoeyTan21, @TheoMathurin and @Web4everyone32, and a special welcome to our first-time Panel contributors 🎉 @abdullahbukhari006, @ankit-sahoo-10, @dineshjingar2001, @Evaloric-ZA, @FrustratedBoy420, @goul4rt, @khushalx, @Krish260653, @LearnerX16, @MahnoorAhmed999, @manavredhu, @mehzaayesh-alt, @MohamedO6, @riturajthakur1, @ruchiwange, @seagrady22, @SilentVotarry, @sparshk13, @SRIVISHNU-SNS, @varun1006, @Vishaltripathi1603 and @wonderg. Thanks also to @philippjfr, @YashAnand69 and @prabhushreyas for their contributions to panel-material-ui 0.18.

<hr>

Install Panel with `conda install panel` or `pip install panel`. To run the Python snippets below, use `pip install -U "panel>=1.12" "panel-material-ui>=0.18" "param>=2.6" pandas`. Panel 1.12 supports panel-material-ui 0.16.6 through 0.18.x.

<hr>

## Multi-page apps with URL routing

You could already use `pn.state.location.sync` to keep filters in the query string. With [`sync_path`](https://github.com/holoviz/panel/pull/9209), opening `/routing/customers/globex` sets `view` to `'customers'` and `customer` to `'globex'`, and changing either parameter updates the URL.

```python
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
```

Save this as `routing.py` and run `panel serve routing.py --subpaths`. The `--subpaths` flag lets the server find the app when you open a link or reload a page below `/routing`.

Choose Globex, then Settings. Each call to `navigate` adds one entry to the browser history without reloading the app. Back restores Globex's page, and Forward takes you to Settings again.

See the [URL guide](https://panel.holoviz.org/en/docs/latest/how_to/state/url.html#sync-the-path) or [build a multi-page app](https://panel.holoviz.org/en/docs/latest/tutorials/intermediate/build_multipage_app.html) with a page for each wind project.

## Serving an app with multiple workers

A **process** runs its own copy of the server. Within a process, **threads** (`--num-threads`) share memory and run your callbacks. On standard Python, threads help when a callback waits for data. On **free-threaded Python** (`python3.14t`), they can also run Python code on several cores at once. An **event loop** handles messages from the browser and sends updates back.

On POSIX systems, `panel serve routing.py --subpaths --num-procs 4` starts four processes. Previously, one process could serve the page and another could open the WebSocket. The second process didn't know about your session, so it ran the app again.

In Panel 1.12, `--num-procs` defaults to [sticky routing](https://github.com/holoviz/panel/pull/9329), so the same process handles both requests.

When 512 visitors opened our sales dashboard at once, sticky routing eliminated reruns and spread the work more evenly across 16 processes. With sticky routing, 95% of visitors got their first filter response within about **18 seconds**, compared with 61 seconds with a shared socket.

<figure>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/startup-dark.png">
    <img src="images/startup.png" width="100%" alt="Bars show the 95th percentile wait in seconds for 512 visitors at once, then two new visitors per second while 256 others are active. With 16 processes: shared socket 61 and 7, sticky routing 18 and 7. On free-threaded Python, the waits were 120 and 26 with 1 loop and 16 threads, 106 and 3 with 4 loops and 8 threads, and 105 and 13 with 8 loops and 16 threads.">
  </picture>
  <figcaption>Bars show the 95th percentile of the wait from page request to first filter response on 10 cores, excluding asset downloads and browser rendering. On the right, 256 other visitors kept changing filters.</figcaption>
</figure>

## Free threading and multiple event loops

You can now split sessions across [multiple event loops](https://github.com/holoviz/panel/pull/9376) in one process. Both free threading and `--num-loops` are **experimental but ready for testing**. To try four loops sharing eight callback threads, run `panel serve routing.py --subpaths --num-loops 4 --num-threads 8` on free-threaded Python.

The loops took longer to open 512 sessions at once because Bokeh runs **one app script at a time** in each process. Once all 512 sessions were open, we measured how many CPU-bound Python callbacks the server could handle per second.

<figure>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/scaling-dark.png">
    <img src="images/scaling.png" width="100%" alt="With 1 ms callbacks, 16 sticky processes handled 4,592 replies per second. With 16 callback threads in one free-threaded process, 8 loops handled 4,048 and 1 loop handled 1,790. With 50 ms callbacks the rates were 183, 166 and 165 respectively.">
  </picture>
  <figcaption>Median replies per second with 512 active sessions on 10 cores. We used 4, 8 or 16 sticky processes on Python 3.14. On free-threaded Python 3.14, we ran either 1 or 8 loops in one process with the same pool of 4, 8 or 16 callback threads.</figcaption>
</figure>

With 50 ms callbacks, 16 threads kept all 10 cores busy while the single event loop sat idle most of the time. With 1 ms callbacks, one loop couldn't keep up, so we used 8 loops to split the work across cores: reading each message, applying the change, then serializing and sending the patch.

For 1 ms callbacks, 8 loops and 16 threads reached 88% of the throughput of 16 sticky processes using **about a third of the memory**. We measured peak memory across the server in separate runs, counting shared memory proportionally.

| Server configuration | Replies/s | Peak memory (MiB) |
|:---------------------|----------:|------------------:|
| 16 sticky processes | 4,592 | 1,130 |
| 1 loop, 16 threads | 1,790 | 303 |
| 8 loops, 16 threads | 4,048 | 371 |

Use sticky processes if many visitors arrive at once. For steady traffic on a smaller memory budget, try multiple loops sharing a thread pool (8 loops and 16 threads in our test).

Please [let us know on Discourse](https://discourse.holoviz.org/) how your app performs. Include your Python build, server flags and number of active sessions.

## New components

[panel-material-ui 0.18](https://panel-material-ui.holoviz.org/releases.html) adds four components to `pn.ui`. The app at the top of this post uses three of them. Pick a plan in the [`NavigationRail`](https://panel-material-ui.holoviz.org/reference/menus/NavigationRail.html) to filter the [`Table`](https://panel-material-ui.holoviz.org/reference/panes/Table.html), or press Ctrl+K (⌘K on a Mac) and type the plan name in the [`CommandPalette`](https://panel-material-ui.holoviz.org/reference/menus/CommandPalette.html).

```python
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
```

<img src="./images/command_palette.png" alt="The command palette over the customer table, with All, Team and Enterprise as options." width="80%"></img>

*Choose Enterprise and press Enter. The palette sets `rail.active`, just as if you'd clicked Enterprise in the rail.*

`Table` searches, sorts and pages through the rows in the browser. You can pass it a list of records or a DataFrame supported by Narwhals. For more than a few thousand rows or for spreadsheet editing, use `Tabulator`.

Pass an exception to [`Traceback`](https://panel-material-ui.holoviz.org/reference/panes/Traceback.html) to show a short error message with buttons to expand or copy the traceback:

```python
import panel as pn

pn.extension()

try:
    seats = int('eighteen')
except ValueError as exc:
    pn.ui.Traceback(exc, title='Could not read the seat count').servable()
```

Panel now lets each design choose how to display errors ([#9254](https://github.com/holoviz/panel/pull/9254)). In a Material app, you also get `Traceback` when a chat callback raises an exception and you've set `callback_exception='verbose'`.

<img src="./images/traceback.png" alt="A ZeroDivisionError in chat with a button to expand the traceback." width="80%"></img>

*A division by zero in a chat callback, shown with the Material `Traceback` component.*

`Page.pending` shows a progress bar while the next view loads. You can update the title and favicon as you navigate, and layouts keep their height while the new children render. `NestedBreadcrumbs` can now search long menus and `compact_below` lets a button hide its label when a toolbar gets too narrow ([panel-material-ui#896](https://github.com/panel-extensions/panel-material-ui/pull/896), [panel-material-ui#902](https://github.com/panel-extensions/panel-material-ui/pull/902)).

`RadioBoxGroup` and `CheckBoxGroup` have a `card` variant. A `Dialog` focuses its first field and runs its `primary_action` on Enter, and a temporary `Drawer` with `inline=True` can cover just its parent container.

## Perspective 5.12 and Tabulator 6.7.1

The `Perspective` pane moves from 3.8 to 5.12.0, with WebGL charts and new box, density and map plots ([#9251](https://github.com/holoviz/panel/pull/9251)). The browser migrates older chart configurations, and the `d3_*` plugin names still work. Unless you set `theme` yourself, the pane follows `pn.config.theme`. The data grid once again respects `editable` and `selectable`.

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

## Queue follow-up questions in chat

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

## Code themes and completions

A highlighted code block used to have a dark background even on a light page. Now you can give `Markdown` and `CodeEditor` the same `code_theme` and both will follow the page's light and dark modes ([#9255](https://github.com/holoviz/panel/pull/9255), [#9269](https://github.com/holoviz/panel/pull/9269)).

<img src="./images/code_theme_1.12.png" alt="GitHub and Solarized syntax highlighting side by side, with light palettes above and dark palettes below." width="100%">

*Each pair shows the same Python code in a Markdown block and a CodeEditor.*

The presets are `github`, `gruvbox`, `paraiso`, `solarized` and `stata`. You can also use one Pygments style for both modes or pass a `(light, dark)` pair. In a Material `Page`, set `theme_config={'code': 'solarized'}` to theme code blocks throughout the page ([panel-material-ui#888](https://github.com/panel-extensions/panel-material-ui/pull/888)).

You can now supply completions to `CodeEditor` from a list or a Python function that takes the prefix at the cursor. Try typing a space and then `out` after `SELECT`. When `output_mw` appears at the top of the list, press Enter to insert the column name:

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

With [Param 2.6](https://param.holoviz.org/releases.html), each expression watches just its direct inputs. Panel panes and `refs=` subscribe to the expression itself ([#9326](https://github.com/holoviz/panel/pull/9326), [param#1297](https://github.com/holoviz/param/pull/1297)).

To see how this and the other performance work in this release add up, we ran Panel's new [asv benchmark suite](https://github.com/holoviz/panel/pull/9444) on Panel 1.11.2 with Param 2.5.0 and on Panel 1.12.0 with Param 2.6.0, on the same machine with Python 3.14 and Bokeh 3.10. Of the 364 benchmarks that both versions can run, 56 got faster, 304 changed by less than 10% and 4 got slower.

| What we measured | 1.11.2 + Param 2.5 | 1.12.0 + Param 2.6 |
|:-----------------|-------------------:|-------------------:|
| Streaming 200 tokens into a `ChatFeed` message | 83.2 ms | 35.7 ms |
| Pushing 10 changes from one slider to 50 rendered sliders through watchers | 189 ms | 91.1 ms |
| Linking one widget to 200 others with `jslink` | 236 ms | 12.1 ms |
| Removing and restoring the last of 1,000 `Tabs` | 8.6 ms | 1.0 ms |
| Inserting and removing one child of a 5,000-child layout | 125 ms | 22.1 ms |
| 100 notebook updates with 10,000 other views in the document | 35.2 ms | 5.1 ms |
| Cleaning up 20 `Location` objects that sync 40 parameters each | 385 ms | 1.5 ms |
| Rendering a first `BootstrapTemplate` in a new process | 53.8 ms | 39.4 ms |

The slower results are `pn.cache` hits, which take about 40 µs (20%) longer per call, and reversing the order of 50 children, about 30 µs slower.

When you replace a view and nothing else holds on to it, Panel now releases its watchers. Changing a filter no longer reruns all the views you've discarded ([#9324](https://github.com/holoviz/panel/pull/9324)). Removing a component from a large page also avoids recomputing the whole Bokeh document ([#9224](https://github.com/holoviz/panel/pull/9224)).

## Other improvements

* When two people edit a shared widget, Panel now [queues each session's edits separately](https://github.com/holoviz/panel/pull/9348). A [slow bound function](https://github.com/holoviz/panel/pull/9350) can no longer overwrite a newer result. In Param 2.6, [batching events in one thread](https://github.com/holoviz/param/pull/1269) no longer holds up notifications in another.
* If a [trusted reverse proxy](https://panel.holoviz.org/en/docs/latest/how_to/server/proxy.html#the-proxy-renames-an-app-path) renames an app, [`--use-xheaders --use-forwarded-uri`](https://github.com/holoviz/panel/pull/9338) returns visitors to the public URL after login. Only enable these flags if the proxy sets or strips the headers and clients can't bypass it.
* On the ASGI server, static assets now carry `ETag` and `Last-Modified` headers and are served gzip-compressed, so `bokeh.min.js` shrinks from 1.39 MB to 0.39 MB for browsers that accept it ([#9391](https://github.com/holoviz/panel/pull/9391), [#9433](https://github.com/holoviz/panel/pull/9433)).
* [`--websocket-nodelay`](https://github.com/holoviz/panel/pull/9384) can speed up small widget updates but may reduce throughput for large ones.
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

* `Perspective` tables are editable by default again. Since Perspective 3.x, the grid had ignored `editable=True`. Pass `editable=False` to keep a table read-only ([#9251](https://github.com/holoviz/panel/pull/9251)).
* `Tabulator` headers now follow their column's alignment unless you specify `header_align`. Set `header_align='left'` to restore the previous alignment ([#9232](https://github.com/holoviz/panel/pull/9232)).
* `Tabulator` renders boolean columns without a formatter as a tick for `True` and nothing for `False`; pass `formatters={'col': {'type': 'plaintext'}}` to keep the text ([#9233](https://github.com/holoviz/panel/pull/9233)).
* `Tabulator.value` and `DataFrame.value` now reject invalid inputs as soon as you assign them. Use `None` or an eager DataFrame supported by Narwhals, such as a pandas or Polars DataFrame or a PyArrow table ([#9216](https://github.com/holoviz/panel/pull/9216)).
* Sliders, numeric inputs and players now raise a `ValueError` for `step <= 0` ([#9265](https://github.com/holoviz/panel/pull/9265)).
* Assigning to a `GridSpec` now raises an `IndexError` for negative indices, empty or reversed slices, or a slice step other than 1 ([#9264](https://github.com/holoviz/panel/pull/9264)).
* `pn.state.block_expiration()` and `unblock_expiration()` now affect only the current session. If you need to keep several sessions alive, call them in each session ([#9347](https://github.com/holoviz/panel/pull/9347)).
* Routes ending in `{name:path}` now also match their bare prefix and take lower priority than other routes. With `--subpaths`, check the full path in `authorize_callback`, including pages below the app route. `pn.state.rel_path` no longer changes when the URL path changes ([#9209](https://github.com/holoviz/panel/pull/9209)).
* `Location.sync` and `sync_path` raise a `ValueError` when asked to sync a parameter that holds a file or a constant or read-only parameter. Syncing a whole object skips such parameters ([#9292](https://github.com/holoviz/panel/pull/9292), [#9416](https://github.com/holoviz/panel/pull/9416)).
* With `--subpaths`, two routes that resolve to the same subpath route now raise a `ValueError`, and index links keep the route as you wrote it ([#9423](https://github.com/holoviz/panel/pull/9423)).
* If an app factory passed to `pn.serve` fails at startup, the browser shows a generic message and the server logs the traceback. Set `pn.config.autoreload = True` to see it in the browser ([#9410](https://github.com/holoviz/panel/pull/9410)).
* With `oauth_refresh_tokens`, Panel now treats an opaque access token with a missing or mismatched expiry cookie as expired, so some users may need one refresh or a new login. Exception handlers for a failed `PasswordInput` update receive a `RuntimeError` without the password ([#9439](https://github.com/holoviz/panel/pull/9439), [#9438](https://github.com/holoviz/panel/pull/9438)).
* In panel-material-ui 0.18, outlined widgets with floating labels are 4px taller with the default margin. `Dialog`, `Popup` and `Backdrop` no longer take up space in their parent layout. A column `FlexBox` now fits its contents unless you ask it to stretch with `sizing_mode="stretch_height"`.

## What comes next

We plan to make the Material components the default in Panel 2.0. If you have questions or want to share what you built, join us on [Discourse](https://discourse.holoviz.org/) or [Discord](https://discord.gg/AXRHnJU6sP), and please report bugs and ideas on [GitHub](https://github.com/holoviz/panel/issues).

## Changelog

For the full list of changes, see the [Panel 1.12.0 changelog](https://github.com/holoviz/panel/releases/tag/v1.12.0) and the [panel-material-ui 0.18.0 release notes](https://panel-material-ui.holoviz.org/releases.html).

### 🚀 Features

* Map parameters to the URL path with `pn.state.location.sync_path(obj, '/projects/{project}')`. Serve the app with `panel serve app.py --subpaths` or `pn.serve(app, subpaths=True)` so a bookmarked path also works on reload. Use `location.url()` to build links relative to the app and `location.navigate()` to change the path, query and fragment in one history entry ([#9209](https://github.com/holoviz/panel/pull/9209), [#9267](https://github.com/holoviz/panel/pull/9267), [#9270](https://github.com/holoviz/panel/pull/9270))
  * With `--subpaths`, `authorize_callback` receives the full request path. Check both the protected route and its subpaths, e.g. `path == '/admin' or path.startswith('/admin/')`
  * To return HTTP 404 with your own page for a missing route, call `pn.state.set_response_status(404)` before Panel serves the page
* Add `focus()`, `goto()`, a two-way `cursor` and undoable `replace()` edits to `CodeEditor`. Supply `completions` as a list or a Python function of the prefix, and set `run_key` and `format_key` to trigger the `run` and `format` events ([#9323](https://github.com/holoviz/panel/pull/9323), [#9332](https://github.com/holoviz/panel/pull/9332), [#9333](https://github.com/holoviz/panel/pull/9333))
* Set `when_busy='queue'` on `ChatFeed` or `ChatInterface` to hold new messages until the current callback finishes. The default is still `'block'`, and `'interrupt'` is equivalent to `adaptive=True` ([#9288](https://github.com/holoviz/panel/pull/9288))
* Add WebGL charts to `Perspective`, including box plots, density plots and maps. Existing `d3_*` plugin names select the corresponding new charts ([#9251](https://github.com/holoviz/panel/pull/9251))

### ⚠️ Behaviour changes

* On POSIX, `panel serve --num-procs N` now uses sticky routing so a reconnect can return to the worker that owns the session. Pass `--num-procs-mode shared` to keep the previous behaviour. Panel warns and falls back to shared mode with TLS or `--unix-socket` ([#9329](https://github.com/holoviz/panel/pull/9329))
* A route such as `/files/{name:path}` now also matches `/files`. Tornado checks static files and other server endpoints first. Among equally specific app routes, it tries routes ending in `{name:path}` last. Unmatched optional groups no longer appear as `"None"` in `pn.state.route_params` ([#9209](https://github.com/holoviz/panel/pull/9209))
* Back and Forward now update parameters synced with the path or query string. `pn.state.location.query_params` reflects the current query, but `pn.state.rel_path` no longer changes with the pathname. Use `navigate(query=...)` to replace the entire query or `update_query()` to change individual keys. Pass `replace=True` to `sync()`, `sync_path()` or `navigate()` to avoid adding a history entry. Changing the theme in a Fast template no longer adds one ([#9209](https://github.com/holoviz/panel/pull/9209), [#9214](https://github.com/holoviz/panel/pull/9214))
* `Perspective` now honours `editable=True`, the default, so users can edit datagrid cells. Edits stay in the browser and do not update the Python data. For a read-only grid, set `editable=False` and use `selectable` to control row selection. Unless you set `theme`, the pane follows `pn.config.theme` ([#9251](https://github.com/holoviz/panel/pull/9251))
* `Tabulator` headers now follow their column's alignment. Set `header_align='left'` for the old alignment. Boolean columns now show a tick for true and a blank for false unless you supply a formatter. Users can no longer sort by the generated expand or button columns ([#9232](https://github.com/holoviz/panel/pull/9232), [#9233](https://github.com/holoviz/panel/pull/9233))
* `Tabulator` and the `DataFrame` widget now validate `value` before assignment. Pass an eager DataFrame supported by Narwhals or `None`. A Series, dictionary or lazy frame raises `ValueError` and leaves the previous value in place ([#9216](https://github.com/holoviz/panel/pull/9216))
* Sliders, numeric inputs and `Player` now reject `step <= 0` with a `ValueError`. Assigning to `GridSpec` with a negative index, an empty or reversed slice or a slice step other than 1 raises `IndexError` ([#9265](https://github.com/holoviz/panel/pull/9265), [#9264](https://github.com/holoviz/panel/pull/9264))
* Image, PDF, audio and video panes now validate changes to `object` just as they do on construction and keep the previous object if the new one is invalid ([#9293](https://github.com/holoviz/panel/pull/9293))
* `pn.state.block_expiration()` and `pn.state.unblock_expiration()` now affect only the current session. Call them in each session you want to keep alive ([#9347](https://github.com/holoviz/panel/pull/9347))
* From a worker thread without an event loop, `pn.state.schedule_task()` now uses the event loop of a running Panel server. Start the server first or the call raises `RuntimeError` ([#9345](https://github.com/holoviz/panel/pull/9345))
* `location.sync(obj)` now skips parameters that cannot be represented safely in the URL. Explicitly syncing a file-backed pane's `object` or a `FileDownload` widget's `file` or `data` raises `ValueError` ([#9292](https://github.com/holoviz/panel/pull/9292))
* Chat now renders typed or edited messages and uploaded `text/*` files as Markdown by default, so typing an image URL leaves it as text. Only text panes and text inputs show the edit icon ([#9294](https://github.com/holoviz/panel/pull/9294))
* For generators, the loading indicator now clears after the first yield instead of waiting for the generator to finish ([#9245](https://github.com/holoviz/panel/pull/9245))
* `panel serve` imports only the REST provider requested with `--rest-provider`. If your app relies on import side effects from another provider, import it explicitly ([#9261](https://github.com/holoviz/panel/pull/9261))

* `location.sync(obj)` now skips constant and read-only parameters and, while an app is being built, no longer adds missing defaults to `location.search` or `location.query_params`. A query parameter in the link wins over a reset made by a path watcher on load and on Back or Forward, and if the link omits it the reset stands. With `reload=True`, the browser's initial query wins. Single-page apps keep query edits made during setup or `pn.state.onload` ([#9416](https://github.com/holoviz/panel/pull/9416), [#9428](https://github.com/holoviz/panel/pull/9428))
* With `--subpaths`, index links, titles, redirects and startup URLs keep the app's route as you wrote it instead of Tornado's escaped form, e.g. `./sales-q4` rather than `./sales\-q4`. If two routes resolve to the same subpath route, Panel raises a `ValueError` naming both ([#9423](https://github.com/holoviz/panel/pull/9423))
* If an app factory passed to `pn.serve` raises during startup, the browser shows a generic message and the server logs the traceback. Set `pn.config.autoreload = True` to show the traceback in the browser during development ([#9410](https://github.com/holoviz/panel/pull/9410))

### ✨ Enhancements

* Extend `pn.ui` with `Folium` and `WebP`, and with `NavigationRail`, `Table`, `Traceback` and `CommandPalette` when the installed version of panel-material-ui provides them ([#9296](https://github.com/holoviz/panel/pull/9296), [#9211](https://github.com/holoviz/panel/pull/9211), [#9241](https://github.com/holoviz/panel/pull/9241), [#9262](https://github.com/holoviz/panel/pull/9262), [#9295](https://github.com/holoviz/panel/pull/9295))
* Set `code_theme` on `Markdown` and `CodeEditor` to use the same syntax highlighting in both. Choose a preset such as `'github'` that follows the page's light or dark mode, a Pygments style or a pair of styles. `panel.theme.code.code_theme_palettes()` returns the resolved colours ([#9255](https://github.com/holoviz/panel/pull/9255), [#9269](https://github.com/holoviz/panel/pull/9269), [#9268](https://github.com/holoviz/panel/pull/9268))
* Show the visible row range and total row count on paginated `Tabulator` tables. Set `page_size_options` to let users choose the number of rows per page and `placeholder` to show plain text when the table is empty ([#9233](https://github.com/holoviz/panel/pull/9233), [#9313](https://github.com/holoviz/panel/pull/9313), [#9270](https://github.com/holoviz/panel/pull/9270))
* Read the labels of `Tabs` and `Accordion` in order with `labels`, and inspect the pane currently displayed by a bound function or reference with `current_pane` ([#9212](https://github.com/holoviz/panel/pull/9212), [#9222](https://github.com/holoviz/panel/pull/9222))
* Let designs supply components by role through `Design.component_roles` and `Design.resolve_role()`. Panel uses the `'traceback'` role to display errors ([#9254](https://github.com/holoviz/panel/pull/9254))
* Declare imports in `ReactiveESM._esm_externals` to let the browser resolve them from the import map instead of bundling a second copy with `panel compile`. Recompile shared bundles to include mappings from all components ([#9230](https://github.com/holoviz/panel/pull/9230), [#9363](https://github.com/holoviz/panel/pull/9363))

### ⚡ Performance

* Once Param 2.6 is released, Panel will watch reactive expressions directly in function and method panes and in `refs=` instead of watching every input ([#9326](https://github.com/holoviz/panel/pull/9326))
* Detach removed models without walking the entire Bokeh document and apply design styles only to newly added children ([#9224](https://github.com/holoviz/panel/pull/9224), [#9225](https://github.com/holoviz/panel/pull/9225))
* Share columns with Bokeh instead of keeping extra copies when streaming and patching `Perspective` data ([#9218](https://github.com/holoviz/panel/pull/9218))
* Avoid recording duplicate extensions on repeated calls to `pn.extension()` ([#9319](https://github.com/holoviz/panel/pull/9319))
* On the Tornado server, opt in to `TCP_NODELAY` with `pn.serve(app, websocket_nodelay=True)` or `panel serve app.py --websocket-nodelay`. This can reduce latency for small WebSocket messages at the cost of sending more TCP segments during bulk transfers ([#9384](https://github.com/holoviz/panel/pull/9384))
* Serve gzip-compressed BokehJS and other static assets from the ASGI server when the browser accepts them, caching the compressed result. This reduces the transfer for `bokeh.min.js` from 1.39 MB to 0.39 MB ([#9433](https://github.com/holoviz/panel/pull/9433))
* Register JS links up to 23 times faster on a slider with many targets, select children of `ReactiveESM` components about 8 times faster and skip unchanged model counts and repeated notebook comm lookups when layouts change ([#9434](https://github.com/holoviz/panel/pull/9434), [#9432](https://github.com/holoviz/panel/pull/9432))
* Watch each parameter once per `Tabulator` when several filters share it, and index previous titles when replacing the contents of `Tabs` and `Accordion` ([#9430](https://github.com/holoviz/panel/pull/9430), [#9431](https://github.com/holoviz/panel/pull/9431))
* Reuse queued rows in `ChatInterface` and the `Markdown` pane in `ChatMessage` while a response streams. Appending 40 queued messages builds 40 rows instead of 820 ([#9429](https://github.com/holoviz/panel/pull/9429))
* Apply a `Location` query only to the newly registered object in `location.sync()` and detach watchers on session teardown without rewriting the URL ([#9428](https://github.com/holoviz/panel/pull/9428))
* Stream the disk-cache LRU scan instead of loading every cached payload at once, which lowered peak memory about 30 times in a 64-entry benchmark. Thanks to @Web4everyone32 ([#9400](https://github.com/holoviz/panel/pull/9400))

### 🔒 Security

* In apps that synced a `FileDownload` widget or a file-backed pane with the URL, users could change the query string to choose which server file Panel sent to the browser or which URL a pane loaded. This was possible even when the app called `location.sync(widget)` without a parameter list. Panel now blocks URL sync for the widget's `file` and the pane's `object` ([#9292](https://github.com/holoviz/panel/pull/9292))
* With `oauth_refresh_tokens`, Panel accepted an opaque access token when its expiry cookie was missing or unreadable. It now refreshes the token or asks the user to sign in again when it cannot establish a deadline, and the signed cookie binds the deadline to the access token. Users with an opaque token and an old expiry cookie may need one refresh or a new login ([#9439](https://github.com/holoviz/panel/pull/9439))
* Keep `PasswordInput` values out of debug logs. Exception handlers now receive a `RuntimeError` for failed password updates that names the original exception type but omits its message and traceback ([#9438](https://github.com/holoviz/panel/pull/9438))

### 🐛 Bug Fixes

#### Threaded and free-threaded apps

* Initialise each session and run its `onload` callbacks only once, even when several requests arrive for the same reusable session ([#9343](https://github.com/holoviz/panel/pull/9343), [#9347](https://github.com/holoviz/panel/pull/9347))
* Keep overlapping document holds until the last worker exits, preserve all changes if any hold requests `collect` and avoid echoing Python updates back as browser events ([#9347](https://github.com/holoviz/panel/pull/9347), [#9282](https://github.com/holoviz/panel/pull/9282), [#9366](https://github.com/holoviz/panel/pull/9366))
* Prevent workers and scheduled tasks from inheriting another session's document and schedule each task name only once across threads ([#9345](https://github.com/holoviz/panel/pull/9345))
* Process edits to shared widgets in the session that made them ([#9348](https://github.com/holoviz/panel/pull/9348))
* Keep template designs local to each document and apply updates that arrive while a shared component renders ([#9349](https://github.com/holoviz/panel/pull/9349))
* Discard stale callback results and prevent concurrent layout appends from overwriting one another ([#9350](https://github.com/holoviz/panel/pull/9350))
* Avoid deadlocks when callable children or `objects` watchers update another layout ([#9362](https://github.com/holoviz/panel/pull/9362))
* Process `CodeEditor` edits and shortcuts in order so `run` and `format` use the latest text ([#9363](https://github.com/holoviz/panel/pull/9363))
* Scope custom `pn.cache` hash functions to the call that supplied them and synchronise cache creation and eviction ([#9344](https://github.com/holoviz/panel/pull/9344))
* Keep cache keys distinct for nested functions with custom hashers. With `pn.cache(per_session=True)`, calling `.clear()` now clears only the current session's results ([#9360](https://github.com/holoviz/panel/pull/9360))
* Give concurrent notebook runs separate Matplotlib figures and cell output buffers, limit `safe_embed` to the current embed and serialise PNG exports that share a browser. Run `snakeviz` and `memray` profiles one session at a time ([#9351](https://github.com/holoviz/panel/pull/9351), [#9359](https://github.com/holoviz/panel/pull/9359))
* Keep views of a shared component updating when one of them closes, and stop reactive updates from outliving their inputs. Queued streams, patches and pane updates skip closed views, relabelling `Tabs` or `Accordion` keeps the binding to `objects` and a synchronous `ParamRef` function that returns `Skip` keeps the previous result ([#9418](https://github.com/holoviz/panel/pull/9418))
* Keep linked `DataModel` and `ReactiveESM` components in sync with Python by ignoring their own echoed writes and superseded edits, and keep frozen documents and notebook comms consistent when document holds overlap ([#9417](https://github.com/holoviz/panel/pull/9417), [#9414](https://github.com/holoviz/panel/pull/9414))
* Tie periodic callbacks, `onload` callbacks and scheduled tasks to their own run and session. A restarted periodic callback no longer inherits the previous run's counter, and `onload` runs every callback before it reports errors ([#9415](https://github.com/holoviz/panel/pull/9415))
* Keep `pn.cache(per_session=True)` results from outliving their session and stop lookups started before `.clear()` from writing stale entries back ([#9413](https://github.com/holoviz/panel/pull/9413))
* Make OAuth active-user tracking thread-safe with `--num-loops` and share one token refresh between concurrent requests ([#9427](https://github.com/holoviz/panel/pull/9427))
* Disconnect removed `Tabs` models and give each theme its own stylesheet cache ([#9422](https://github.com/holoviz/panel/pull/9422))

#### Server and authentication

* When a reverse proxy remaps an app, enable both `--use-xheaders` and `--use-forwarded-uri` to use the original path in `X-Forwarded-Uri` for login redirects. With `PanelASGI`, set `use_xheaders=True` and `use_forwarded_uri=True`. Configure the proxy to overwrite or clear this header on every route ([#9338](https://github.com/holoviz/panel/pull/9338))
* Route HTTP and WebSocket requests for a sticky session to the same worker, even when `pull_session()` opens the session first. Read the `panel_worker` cookie with Tornado's parser so unrelated cookies cannot hide it, and keep a session's route until the last app using its ID releases it ([#9364](https://github.com/holoviz/panel/pull/9364), [#9425](https://github.com/holoviz/panel/pull/9425))
* Send `ETag` and `Last-Modified` for ASGI static and component resources so conditional requests return `304`. Only URLs with `?v=` or an exact package version in the path get a long cache lifetime ([#9391](https://github.com/holoviz/panel/pull/9391))
* Serve static files of a directory app at `/` with `subpaths=True` on ASGI and keep the trailing slash so `/p/sales/` resolves relative resources like `/p/sales` ([#9424](https://github.com/holoviz/panel/pull/9424))
* Keep Panel's `Location`, the URL and the browser history in sync: Back returns to the previous page after corrections and redirects, reloads no longer add duplicate history entries and links keep named selector values, arrays and bracketed IPv6 hosts ([#9416](https://github.com/holoviz/panel/pull/9416))
* Keep float-like query values such as `nan`, `inf`, `1_000` and `' 1 '` as strings in `parse_query`. Thanks to @ankit-sahoo-10 ([#9441](https://github.com/holoviz/panel/pull/9441))
* Restore notebook run globals, `show` and `MPLBACKEND` when overlapping runs exit and apply a notebook's saved cell order once ([#9426](https://github.com/holoviz/panel/pull/9426))
* Keep Bokeh data callbacks working in Panel notebooks after `pn.io.push_notebook`. Thanks to @khushalx ([#9408](https://github.com/holoviz/panel/pull/9408))
* Wait for the initial `BrowserInfo` values and URL fragment before running `pn.state.onload` callbacks ([#9365](https://github.com/holoviz/panel/pull/9365))
* Restore empty text fields from the URL on Back, Forward and reload, and keep the initial query string from overwriting changes made in `onload` ([#9361](https://github.com/holoviz/panel/pull/9361), [#9370](https://github.com/holoviz/panel/pull/9370))
* Finish closing sockets before a threaded server shuts down its event loop ([#9371](https://github.com/holoviz/panel/pull/9371))
* Stop refreshing OAuth tokens when the user's last session ends, even after WebSocket reconnects ([#9217](https://github.com/holoviz/panel/pull/9217))
* Load resources relative to the original page after navigation and on URLs ending in a slash ([#9209](https://github.com/holoviz/panel/pull/9209), [#9317](https://github.com/holoviz/panel/pull/9317))
* Preserve index page titles and links when the URL has a prefix or query string ([#9312](https://github.com/holoviz/panel/pull/9312))
* Match start and end counters in periodic callback logs and handle missing entries in the admin timeline ([#9291](https://github.com/holoviz/panel/pull/9291))
* Handle a missing kernel spec manager in Jupyter preview ([0d4bebf](https://github.com/holoviz/panel/commit/0d4bebf4ae413cd3feea9ff1b6ea2609f4fe0f1d))
* Avoid the deprecated `datetime.utcnow()` when checking token expiry ([#9205](https://github.com/holoviz/panel/pull/9205))

#### Tables and widgets

* Apply `Tabulator.add_filter()` to index levels, stop watching filters when removed and leave masks returned by custom filters intact. Keep fractional filter values on integer columns and interpret `'false'` correctly on boolean columns ([#9199](https://github.com/holoviz/panel/pull/9199), [#9227](https://github.com/holoviz/panel/pull/9227), [#9274](https://github.com/holoviz/panel/pull/9274), [#9257](https://github.com/holoviz/panel/pull/9257))
* Return the same rows for `Tabulator` header filters in pandas, Polars and PyArrow, ignore null entries in numeric and boolean list filters and show the last available page when a remote page disappears ([#9420](https://github.com/holoviz/panel/pull/9420))
* Accept `datetime.date`, `datetime.datetime` and `pd.Timestamp` as `Tabulator` filter values, including date ranges from a `DateRangePicker`. Thanks to @mehzaayesh-alt ([#9308](https://github.com/holoviz/panel/pull/9308))
* Keep earlier rows selected in a remotely paginated `Tabulator` until the integer `selectable` limit is reached. Thanks to @SRIVISHNU-SNS ([#9386](https://github.com/holoviz/panel/pull/9386))
* Sort the `colors` thresholds of `Number` and `Dial` before picking a color so their order no longer matters. Thanks to @MohamedO6 ([#9395](https://github.com/holoviz/panel/pull/9395))
* Stop `Tqdm` from leaving a file open on every call and keep a `file` passed by the user. Thanks to @ruchiwange ([#9445](https://github.com/holoviz/panel/pull/9445))
* Show mixed-type hierarchical index labels as text and apply pandas `Styler` cell styles to hierarchical `Tabulator` rows ([#9284](https://github.com/holoviz/panel/pull/9284), [#9279](https://github.com/holoviz/panel/pull/9279))
* Keep `Tabulator` design stylesheets when switching themes, redraw on `theme_classes` changes and let panel-material-ui 0.18 supply its own table styles ([#9232](https://github.com/holoviz/panel/pull/9232), [#9233](https://github.com/holoviz/panel/pull/9233), [#9241](https://github.com/holoviz/panel/pull/9241))
* Apply data and configuration changes made while `Perspective` loads and free the new table if the view is removed during a reload ([#9277](https://github.com/holoviz/panel/pull/9277), [#9271](https://github.com/holoviz/panel/pull/9271))
* Avoid duplicating rows when replacing `Perspective.object` ([#9370](https://github.com/holoviz/panel/pull/9370))
* Keep `Perspective.stream()` from adding an `index` column to the pandas DataFrame in `object`. Start the index at zero for an empty DataFrame and honour `rollover` and `reset_index` when streaming a dictionary ([#9218](https://github.com/holoviz/panel/pull/9218))
* Apply `rollover` when streaming scalar dictionaries and Series to `Perspective`, and tie queued updates and event listeners to the viewer that created them so a failed schema change restores the previous table ([#9421](https://github.com/holoviz/panel/pull/9421))
* Validate a `DatetimeRangePicker` selection against the new bounds when both change together, and respect explicit input heights in the Material and Fast designs ([#9215](https://github.com/holoviz/panel/pull/9215), [#9280](https://github.com/holoviz/panel/pull/9280))
* Accept `pn.ui.Row` and `pn.ui.Column` as the `layout` of a `NestedSelect` ([#9336](https://github.com/holoviz/panel/pull/9336))
* Make the `Tqdm` progress bar respect its initial value and maximum and follow the session's design and theme ([#9331](https://github.com/holoviz/panel/pull/9331), [#9253](https://github.com/holoviz/panel/pull/9253))
* Let `Debugger` filter log records when used directly in a template without a parent layout ([#9318](https://github.com/holoviz/panel/pull/9318))

#### Panes, layouts and templates

* Preserve callbacks on Bokeh models moved between layouts and update shared plot ranges when a hidden tab becomes visible ([#9192](https://github.com/holoviz/panel/pull/9192), [#9266](https://github.com/holoviz/panel/pull/9266))
* Draw interactive Matplotlib plots at the browser's device pixel ratio and redraw container-sized Vega charts when their parent resizes in the same frame ([#9309](https://github.com/holoviz/panel/pull/9309), [#9283](https://github.com/holoviz/panel/pull/9283))
* Keep `DeckGL` layers paired with the right data sources and show a message when WebGL is unavailable ([#9200](https://github.com/holoviz/panel/pull/9200), [#9161](https://github.com/holoviz/panel/pull/9161))
* Render pandas Series in the `HTML` pane and honour `justify` for column headings in the `DataFrame` pane ([#9116](https://github.com/holoviz/panel/pull/9116), [#9206](https://github.com/holoviz/panel/pull/9206))
* Prevent bound functions and `interact` from overwriting panes returned explicitly or through `__panel__` ([#9327](https://github.com/holoviz/panel/pull/9327), [#9358](https://github.com/holoviz/panel/pull/9358))
* Release dependency watchers when bound panes are garbage collected and stop watching a nested input when its observed owner is cleared ([#9324](https://github.com/holoviz/panel/pull/9324), [#9418](https://github.com/holoviz/panel/pull/9418))
* Mount replacement React children before the browser paints, yield between nested mounts and apply child changes received during rendering. Discard views that finish building after their parent is removed ([#9314](https://github.com/holoviz/panel/pull/9314), [#9322](https://github.com/holoviz/panel/pull/9322), [#9281](https://github.com/holoviz/panel/pull/9281), [#9333](https://github.com/holoviz/panel/pull/9333))
* Keep the other entries in an import map when one specifier conflicts, and resolve stylesheets inherited from a parent design's modifiers ([#9290](https://github.com/holoviz/panel/pull/9290), [#9304](https://github.com/holoviz/panel/pull/9304))
* Select the notification area for each session's design, keep it from taking up layout space in stretch mode and release built-in and Material notification views when the session expires ([#9204](https://github.com/holoviz/panel/pull/9204), [#9258](https://github.com/holoviz/panel/pull/9258), [#9223](https://github.com/holoviz/panel/pull/9223), [#9325](https://github.com/holoviz/panel/pull/9325))
* Respect `WidgetBox(horizontal=True)`, size the main area of `MaterialTemplate` correctly and draw the `Pipeline` progress diagram on a transparent background ([#9276](https://github.com/holoviz/panel/pull/9276), [#9278](https://github.com/holoviz/panel/pull/9278), [#9297](https://github.com/holoviz/panel/pull/9297))
* Keep unsent `ChatFeed` messages when one is invalid or a post-hook raises, send once on Enter after the input controls are rebuilt and render captions on queued uploads ([#9419](https://github.com/holoviz/panel/pull/9419))
* Stop treating `ReactiveHTML` children as references and match `loading` exactly rather than as a substring when collecting linkable parameters. Thanks to @SRIVISHNU-SNS and @seagrady22 ([#9409](https://github.com/holoviz/panel/pull/9409), [#9392](https://github.com/holoviz/panel/pull/9392))
* Stop `stream_to` from looping forever when a chat message ends in two or more images, and raise a `ValueError` when a message has nothing to stream text into. Thanks to @sparshk13 ([#9446](https://github.com/holoviz/panel/pull/9446))
* Open links in the `JSON` pane in a new tab so following one cannot disconnect the app in Firefox ([#9435](https://github.com/holoviz/panel/pull/9435))
* Revoke obsolete Blob URLs in the native `PDF` pane when the page changes, the pane is cleared or it is removed ([#9403](https://github.com/holoviz/panel/pull/9403))
* Reject empty slices with an omitted start in `GridSpec`, keep a pane's inline SVG in the encoding that passed validation and skip destroyed documents when preprocessing ([#9418](https://github.com/holoviz/panel/pull/9418))

### ⚙️ Compatibility

* Raise the minimum Param version from 2.1 to 2.5 for `param.DataFrameLike` and support `panel-material-ui>=0.16.6,<0.19` ([#9216](https://github.com/holoviz/panel/pull/9216), [#9211](https://github.com/holoviz/panel/pull/9211))
* Allow Bokeh 3.11 (`bokeh >=3.10.0,<3.12.0`)
* Update Tabulator to 6.7.1 and Perspective to 5.12.0 ([#9235](https://github.com/holoviz/panel/pull/9235), [#9251](https://github.com/holoviz/panel/pull/9251))
* Update DOMPurify to 3.5.1 ([#9220](https://github.com/holoviz/panel/pull/9220))
* Update `ws` in the JupyterLite build ([#9213](https://github.com/holoviz/panel/pull/9213))
* Update `cross-spawn` in Panel's development dependencies ([#9203](https://github.com/holoviz/panel/pull/9203))
* Update Vite on the homepage ([#9346](https://github.com/holoviz/panel/pull/9346))

### 📚 Documentation

* Show `pn.ui` examples in the main reference gallery and link to the classic notebooks. Include custom components, extensions and the missing VTK, Folium and WebP pages, and support examples that import helpers from panel-material-ui submodules ([#9334](https://github.com/holoviz/panel/pull/9334), [#9248](https://github.com/holoviz/panel/pull/9248), [#9286](https://github.com/holoviz/panel/pull/9286), [#9296](https://github.com/holoviz/panel/pull/9296), [#9243](https://github.com/holoviz/panel/pull/9243))
* Add a guide to multi-page apps with URL routing and tutorials on authentication and deployment. Fix the tutorial apps and test them against the examples in the docs ([#9249](https://github.com/holoviz/panel/pull/9249), [#9247](https://github.com/holoviz/panel/pull/9247), [#9237](https://github.com/holoviz/panel/pull/9237))
* Place the `DynamicMap` controls below the plots in the introductory HoloViews examples and use `widget_box` to access the controls in the custom layouts ([#9368](https://github.com/holoviz/panel/pull/9368), [#9372](https://github.com/holoviz/panel/pull/9372))
* Show bundled library versions in the `LaTeX` and `VTKVolume` references, use `label` instead of the deprecated `name` in the reference notebooks, explain how `pn.bind` and `pn.depends` handle fixed arguments, call `button.controls()` in the `Button` example and document how startup errors appear. Thanks to @SilentVotarry, @ruchiwange, @LearnerX16 and @Krish260653 ([#9310](https://github.com/holoviz/panel/pull/9310), [#9437](https://github.com/holoviz/panel/pull/9437), [#9178](https://github.com/holoviz/panel/pull/9178), [#9405](https://github.com/holoviz/panel/pull/9405), [#9410](https://github.com/holoviz/panel/pull/9410))
* Document `show_value` in the slider references and fix links in the README and the WebSocket configuration guide ([#9181](https://github.com/holoviz/panel/pull/9181), [#9289](https://github.com/holoviz/panel/pull/9289), [#9239](https://github.com/holoviz/panel/pull/9239))

### 🧪 Testing

* Wait for Perspective configuration updates, reduce the data sent in Plotly update tests and accept the DeckGL fallback on browsers without WebGL. Release temporary pane subclasses after URL sync tests ([#9259](https://github.com/holoviz/panel/pull/9259), [#9272](https://github.com/holoviz/panel/pull/9272), [#9263](https://github.com/holoviz/panel/pull/9263), [#9219](https://github.com/holoviz/panel/pull/9219), [#9299](https://github.com/holoviz/panel/pull/9299))
* Bound the shutdown time for threaded FastAPI test servers and return booleans from UI test wait callbacks ([#9340](https://github.com/holoviz/panel/pull/9340), [#9337](https://github.com/holoviz/panel/pull/9337))

You can find the [example apps and screenshot script](https://github.com/holoviz-dev/blog/tree/main/posts/panel_release_1.12/examples) alongside this post.
