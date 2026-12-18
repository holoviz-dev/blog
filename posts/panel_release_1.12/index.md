---
title: "Panel 1.12.0 Release"
date: "2026-12-22" # TODO(Philipp): set to the date 1.12.0 final is published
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

Many thanks to @philippjfr, @hoxbro, @Adithya6721, @AaryanRS, @chetansoni1569, @chiruu12, @JoeyTan21 and @TheoMathurin, and a special welcome to our first-time Panel contributors 🎉 @abdullahbukhari006, @dineshjingar2001, @Evaloric-ZA, @FrustratedBoy420, @goul4rt, @khushalx, @MahnoorAhmed999, @MohamedO6, @riturajthakur1, @varun1006 and @Vishaltripathi1603. Thanks also to @philippjfr, @YashAnand69 and @prabhushreyas for their contributions to panel-material-ui 0.18.

<!-- TODO(Philipp): recheck both contributor lists against the final release notes. -->

<hr>

Install Panel with `conda install panel` or `pip install panel`. To run the Python snippets below, use `pip install -U "panel>=1.12" "panel-material-ui>=0.18" "param>=2.6" pandas`. Panel 1.12 requires Param 2.5 or later and supports panel-material-ui 0.16.6 through 0.18.x.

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

A Panel server can spread work in three ways:

* **Processes** (`--num-procs`) are separate copies of the server. They use every core, but each one loads your app and its data on its own.
* **Threads** (`--num-threads`) run callbacks in a pool inside one process and share its memory. On regular Python only one thread runs Python code at a time, so threads mostly help while callbacks wait on I/O. On **free-threaded Python** (the `python3.14t` build, without the GIL) they run on several cores at once.
* **Event loops** (`--num-loops`, new in 1.12) handle the WebSocket messages and document updates of their sessions. With one loop, all of that runs on a single thread, however many callback threads you add.

With `panel serve routing.py --subpaths --num-procs 4`, one worker could serve the page and another could open its WebSocket. The second worker had no record of the session, so it could run your app a second time.

We've made **sticky routing** the default for `--num-procs` ([#9329](https://github.com/holoviz/panel/pull/9329)). Panel uses the Bokeh session ID to send the WebSocket to the process that served the page. A `panel_worker` cookie sends you back to that process when you reload.

Multiple processes require POSIX. To use the previous shared socket, pass `--num-procs-mode shared`. Panel also falls back to shared mode if it handles TLS itself or listens on a Unix socket.

If a reverse proxy publishes `/dashboard` as `/site/report`, the prefix alone used to send you to `/site/dashboard` after login. With `--use-xheaders --use-forwarded-uri`, Panel uses `X-Forwarded-Uri` to return you to `/site/report` ([#9338](https://github.com/holoviz/panel/pull/9338)). Only enable these options behind a [trusted proxy](https://panel.holoviz.org/en/docs/latest/how_to/server/proxy.html#the-proxy-renames-an-app-path) that sets or strips the headers and that clients can't bypass.

On an otherwise idle server, enabling `TCP_NODELAY` cut the median round trip for a widget with an empty callback from 44 to 23 ms in our local test. You can try it with [`--websocket-nodelay`](https://github.com/holoviz/panel/pull/9384). We've left it off by default because it can reduce throughput for large updates.

## Free threading and multiple event loops

If one event loop can't keep up with incoming messages, try [`--num-loops`](https://github.com/holoviz/panel/pull/9376). For example, `panel serve routing.py --subpaths --num-loops 4 --num-threads 8` starts four event loops that share a pool of eight callback threads. Each session stays on the loop that created it, even if its WebSocket reconnects.

Multiple loops require Tornado. If you use HTTPS, terminate TLS at a reverse proxy. You can't combine multiple loops with `--num-procs`, Unix sockets, session reuse or autoreload.

We measured median throughput as 512 sessions repeatedly triggered CPU-bound Python callbacks calibrated to take 1 or 50 ms on one core. With 16 threads in one free-threaded Python process, going from one event loop to eight **more than doubled throughput** for short callbacks. For longer callbacks the two lines almost coincide.

<figure>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/scaling-dark.png">
    <img src="images/scaling.png" width="100%" alt="With one event loop, 1 ms callbacks level off near 1,800 replies per second from 4 to 16 threads. With eight loops they reach 4,048, close to 16 processes. For 50 ms callbacks both thread pools reach about 165 replies per second.">
  </picture>
  <figcaption>Saturation tests with 512 active sessions on 10 physical cores of a Ryzen 9 5900X.</figcaption>
</figure>

| Panel | Server configuration | 1 ms<br>replies/s | 50 ms<br>replies/s | Peak PSS (MiB)<br>1 ms / 50 ms |
|:-------|:----------------------------------------|--------------:|---------------:|-----------------------:|
| 1.11.2 | Python 3.14, one process (default) | 470 | 20 | 194 / 194 |
| 1.11.2 | Python 3.14, 16 non-sticky processes | 4,561 | 186 | 1,101 / 1,091 |
| 1.12 | Python 3.14, 16 sticky processes | 4,592 | 183 | 1,130 / 1,109 |
| 1.12 | Free-threaded 3.14, 16 threads, 1 loop | 1,790 | 165 | 303 / 276 |
| 1.12 | Free-threaded 3.14, 16 threads, 8 loops | 4,048 | 166 | 371 / 321 |

We measured peak proportional set size (PSS) for the whole server in separate runs: with Panel 1.12, one process with eight loops used about a third as much memory as 16 sticky processes for 1 ms callbacks.

With `--num-procs 16`, throughput barely changed between versions, even though Panel 1.11.2 reran the app on another worker in 417 of 512 sessions (1 ms) and 420 of 512 (50 ms).

How long does a new user wait? On a sales dashboard with 200,000 orders, we timed each session **from the page request to the first filter response**. When 512 sessions opened at once on Panel 1.12, 16 processes sharing a socket ran the app 426 extra times. Sticky routing avoided those reruns and spread requests more evenly across workers. The 95th percentile fell from 61.46 to 18.43 seconds.

<figure>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/startup-dark.png">
    <img src="images/startup.png" width="100%" alt="Time to interactive in seconds (p50/p95), first for 512 simultaneous opens, then for two opens per second. Panel 1.11.2 default: 174.13/239.77 and 142.86/186.99; 16 non-sticky processes: 47.81/63.77 and 1.72/6.30. Panel 1.12 with 16 shared processes: 21.87/61.46 and 2.76/7.31; 16 sticky processes: 16.59/18.43 and 5.15/6.78. On Python 3.14t, 1 loop and 16 threads: 117.57/120.06 and 22.29/25.81; 4 loops and 8 threads: 103.11/105.75 and 2.27/3.30; 8 loops and 16 threads: 102.15/105.18 and 3.42/13.26.">
  </picture>
  <figcaption>Time to interactive on the same 10 cores, excluding asset downloads and browser rendering. Left: 512 sessions opened together. Right: we replaced two idle sessions per second for a minute while 256 others continuously changed filters. One run per configuration: 16 processes for shared, non-sticky and sticky routing, one for the default and each free-threaded Python 3.14t run.</figcaption>
</figure>

Eight loops were slower than sticky processes in the burst (105.18 seconds at the 95th percentile). Bokeh's process-wide lock lets only one loop run the app script at a time. The median wait for the lock was 1.25 seconds, and the loops held it for 97.59 of the 105.45 seconds in the burst. At two new sessions per second, four loops and eight threads had the lowest 95th percentile (3.30 seconds).

Both free-threaded Python support and `--num-loops` are **experimental but ready for testing**. Please [let us know on Discourse](https://discourse.holoviz.org/) how your app performs, including your Python build, server flags and number of active sessions.

<!-- TODO(Philipp): Recheck #9345 (worker context and schedule_task) and #9361 (URL history) before publication. -->

We've also fixed several issues that affect thread pools on regular Python. Two people editing a shared widget at nearly the same time could lose an edit, or a watcher could run in the wrong session. The widget's value is still shared, but Panel now queues the edits separately for each session ([#9348](https://github.com/holoviz/panel/pull/9348)). And if a slow bound function finishes after a newer call, its result no longer replaces the newer one ([#9350](https://github.com/holoviz/panel/pull/9350)).

Panel now initializes session state once and coordinates `pn.state.onload` callbacks so it doesn't mark the page as loaded while a callback is still running ([#9343](https://github.com/holoviz/panel/pull/9343)). When workers overlap in `pn.io.hold()`, the document stays on hold until the last worker leaves ([#9347](https://github.com/holoviz/panel/pull/9347)).

Custom `pn.cache` hash functions now apply only to the call that supplied them, and concurrent cache misses respect `max_items` ([#9344](https://github.com/holoviz/panel/pull/9344)). A shared component picks up the design of the page rendering it, and two notebooks running at once keep their `display()` output separate. PNG exports take turns using the shared browser ([#9349](https://github.com/holoviz/panel/pull/9349), [#9351](https://github.com/holoviz/panel/pull/9351)).

Param 2.6 also protects watcher registration and changes to references across threads. One thread can now batch or discard events without swallowing another thread's notifications, and `edit_constant(obj)` only allows writes to that object in the thread and task that opened the block ([param#1268](https://github.com/holoviz/param/pull/1268), [param#1269](https://github.com/holoviz/param/pull/1269), [param#1270](https://github.com/holoviz/param/pull/1270), [param#1266](https://github.com/holoviz/param/pull/1266)).

## New components

<!-- TODO(Philipp): Recheck the four component links and the Tabulator styling guide when the 0.18 docs go live. -->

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

* `Perspective` tables are editable by default again. Since Perspective 3.x, the grid had ignored `editable=True`. Pass `editable=False` to keep a table read-only ([#9251](https://github.com/holoviz/panel/pull/9251)).
* `Tabulator` headers now follow their column's alignment unless you specify `header_align`. Set `header_align='left'` to restore the previous alignment ([#9232](https://github.com/holoviz/panel/pull/9232)).
* `Tabulator` renders boolean columns without a formatter as a tick for `True` and nothing for `False`; pass `formatters={'col': {'type': 'plaintext'}}` to keep the text ([#9233](https://github.com/holoviz/panel/pull/9233)).
* `Tabulator.value` and `DataFrame.value` now reject invalid inputs as soon as you assign them. Use `None` or an eager DataFrame supported by Narwhals, such as a pandas or Polars DataFrame or a PyArrow table ([#9216](https://github.com/holoviz/panel/pull/9216)).
* Sliders, numeric inputs and players now raise a `ValueError` for `step <= 0` ([#9265](https://github.com/holoviz/panel/pull/9265)).
* Assigning to a `GridSpec` now raises an `IndexError` for negative indices, empty or reversed slices, or a slice step other than 1 ([#9264](https://github.com/holoviz/panel/pull/9264)).
* `pn.state.block_expiration()` and `unblock_expiration()` now affect only the current session. If you need to keep several sessions alive, call them in each session ([#9347](https://github.com/holoviz/panel/pull/9347)).
* Routes ending in `{name:path}` now also match their bare prefix and take lower priority than other routes. With `--subpaths`, check the full path in `authorize_callback`, including pages below the app route. `pn.state.rel_path` no longer changes when the URL path changes ([#9209](https://github.com/holoviz/panel/pull/9209)).
* `Location.sync` and `sync_path` raise a `ValueError` when asked to sync a parameter that holds a file, and skip such parameters when syncing a whole object ([#9292](https://github.com/holoviz/panel/pull/9292)).
* In panel-material-ui 0.18, outlined widgets with floating labels are 4px taller with the default margin. `Dialog`, `Popup` and `Backdrop` no longer take up space in their parent layout. A column `FlexBox` now fits its contents unless you ask it to stretch with `sizing_mode="stretch_height"`.

<!-- TODO(Philipp): link the 1.12 section of the upgrade guide once it exists. -->

## What comes next

We plan to make the Material components the default in Panel 2.0. If you have questions or want to share what you built, join us on [Discourse](https://discourse.holoviz.org/) or [Discord](https://discord.gg/AXRHnJU6sP), and please report bugs and ideas on [GitHub](https://github.com/holoviz/panel/issues).

## Changelog

For the full list of changes, see the [Panel 1.12.0 changelog](https://github.com/holoviz/panel/releases/tag/v1.12.0) and the [panel-material-ui 0.18.0 release notes](https://panel-material-ui.holoviz.org/releases.html).

<!-- TODO(Philipp): paste the 1.12.0 section of doc/about/releases.md here once it is written, as in the 1.11 post. -->

You can find the [example apps and screenshot script](https://github.com/holoviz-dev/blog/tree/main/posts/panel_release_1.12/examples) alongside this post.
