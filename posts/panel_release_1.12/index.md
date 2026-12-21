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

Many thanks to @philippjfr, @hoxbro, @Adithya6721, @AaryanRS, @chetansoni1569, @chiruu12, @JoeyTan21, @TheoMathurin and @Web4everyone32, and a special welcome to our first-time Panel contributors 🎉 @abdullahbukhari006, @ankit-sahoo-10, @dineshjingar2001, @Evaloric-ZA, @FrustratedBoy420, @goul4rt, @khushalx, @Krish260653, @LearnerX16, @MahnoorAhmed999, @manavredhu, @mehzaayesh-alt, @MohamedO6, @riturajthakur1, @ruchiwange, @seagrady22, @SilentVotarry, @sparshk13, @SRIVISHNU-SNS, @varun1006, @Vishaltripathi1603 and @wonderg. Thanks also to @philippjfr, @YashAnand69 and @prabhushreyas for their contributions to panel-material-ui 0.18.

<!-- TODO(Philipp): recheck both contributor lists against the final release notes. -->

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

<!-- TODO(Philipp): Recheck #9345 (worker context and schedule_task) and #9361 (URL history) before publication. -->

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

With [Param 2.6](https://param.holoviz.org/releases.html), each expression watches just its direct inputs. Panel panes and `refs=` subscribe to the expression itself ([#9326](https://github.com/holoviz/panel/pull/9326), [param#1297](https://github.com/holoviz/param/pull/1297)).

<!-- TODO(Philipp): Insert the 1.11 vs 1.12 benchmark results here once the rerun with Param 2.6 is complete. -->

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

<!-- TODO(Philipp): link the 1.12 section of the upgrade guide once it exists. -->

## What comes next

We plan to make the Material components the default in Panel 2.0. If you have questions or want to share what you built, join us on [Discourse](https://discourse.holoviz.org/) or [Discord](https://discord.gg/AXRHnJU6sP), and please report bugs and ideas on [GitHub](https://github.com/holoviz/panel/issues).

## Changelog

For the full list of changes, see the [Panel 1.12.0 changelog](https://github.com/holoviz/panel/releases/tag/v1.12.0) and the [panel-material-ui 0.18.0 release notes](https://panel-material-ui.holoviz.org/releases.html).

<!-- TODO(Philipp): paste the 1.12.0 section of doc/about/releases.md here once it is written, as in the 1.11 post. -->

You can find the [example apps and screenshot script](https://github.com/holoviz-dev/blog/tree/main/posts/panel_release_1.12/examples) alongside this post.
