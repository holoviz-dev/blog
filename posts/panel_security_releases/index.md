---
title: "Security releases: Panel 1.11.2, 1.10.2, 1.9.6 and Lumen 1.4.1"
date: "2026-12-01"
description: "Fixes for ten security issues in Panel and Lumen, including a High-severity issue in a Jupyter extension that is on by default wherever Panel is installed alongside Jupyter, and code execution through YAML specs in Lumen. Upgrade, or apply the workarounds."
author: "Philipp Rudiger"
categories: [release, panel, lumen, security]
---

Today we released Panel 1.11.2, 1.10.2 and 1.9.6, and Lumen 1.4.1. They fix four security issues that were reported to us privately over the past week, and six more that our own security audit found. Two of them are serious enough that I'd like everyone affected to act on them today: anyone who runs Jupyter with Panel installed, and anyone who serves Lumen dashboards or Lumen AI.

## The Jupyter preview extension

Panel ships a Jupyter server extension, `panel.io.jupyter_server_extension`, which powers the Panel preview in JupyterLab. Jupyter loads it automatically whenever Panel is installed in the same environment as Jupyter Server. That includes environments where Panel comes in as a dependency of HoloViews or hvPlot, and many distributions and hub images, so you may have it even if you never installed Panel yourself.

In Panel 1.0.0 through 1.11.1, the extension's preview endpoint handled the requested path unsafely and did not protect itself against requests started by other websites. **A user who is logged in to a Jupyter server and clicks a malicious link, or visits a page that redirects them, could have code run on that server**, as their own user and with access to the server's environment variables. That covers JupyterLab, Notebook 7 and JupyterHub single-user servers wherever Panel is installed in the server environment. Panel installed only in a kernel environment is not affected. We rate this High (CVSS 8.8), and the details are in [GHSA-4jp4-79rh-q63h](https://github.com/holoviz/panel/security/advisories/GHSA-4jp4-79rh-q63h).

Exploiting this takes more than a vulnerable install. The user has to be logged in to the Jupyter server in their browser at the time, and has to click the attacker's link or visit a page they control, and the attacker has to know the server's address. That address is predictable for a default local server, such as `http://localhost:8888`. A JupyterHub or cloud deployment sits on its own domain, so it is only exposed to an attacker who knows or can find that address. Once they have it, a single link can reach any logged-in user of the hub, so hub operators should still treat this as urgent.

To check whether a server is affected, run this in the environment that runs Jupyter:

```bash
jupyter server extension list 2>&1 | grep -i panel
```

If it shows `panel.io.jupyter_server_extension` as enabled and you can't upgrade straight away, disable it and restart Jupyter:

```bash
jupyter server extension disable panel.io.jupyter_server_extension
```

Only the Panel preview in JupyterLab depends on the extension, so ordinary notebook use is unaffected.

The fix reworks the extension. Request values now reach the kernel only as Python literals. A preview opened from outside the Jupyter page (a link on another site, a bookmark or a typed URL) shows a confirmation page before any kernel starts. Paths must be existing files under the server root, only Python kernels can be selected, and the extension's WebSocket, static and component routes now require a Jupyter login. If you use the preview pane inside JupyterLab you shouldn't notice any of this, apart from the confirmation page when you open a preview URL directly.

## Two medium-severity fixes

The `Str` pane rendered its text as HTML without escaping it, so untrusted text shown with `pn.pane.Str` could inject markup into the page ([GHSA-fwj9-wv8q-h7x9](https://github.com/holoviz/panel/security/advisories/GHSA-fwj9-wv8q-h7x9)). It now escapes the text.

Panel's OAuth login accepted a callback with an empty `state` parameter, which allowed login cross-site request forgery: an attacker could sign a victim into the attacker's own account ([GHSA-3349-j265-r4mf](https://github.com/holoviz/panel/security/advisories/GHSA-3349-j265-r4mf)). The login now rejects those callbacks.

## Lumen: code execution through YAML specs

Lumen parsed dashboard specifications with PyYAML's full loader, which can construct arbitrary Python objects from tags in the YAML. **Anyone who could change a spec that Lumen loads could run code on the server**, as the server's user and with access to its data source credentials and LLM keys. That includes viewers of a dashboard served with `config.editable: true`, Lumen AI users editing a generated spec, and YAML that an LLM produces after a prompt injection through an uploaded file or document, even with code execution disabled. Lumen's YAML auth mapping file was parsed the same way. We rate this High, and the details are in [GHSA-w949-xvvf-fg5p](https://github.com/holoviz/lumen/security/advisories/GHSA-w949-xvvf-fg5p).

Lumen 1.4.1 parses specs and auth mappings with PyYAML's safe loader, so tags that construct Python objects are rejected. If you can't upgrade straight away, don't serve dashboards with `config.editable: true` to untrusted users, and don't expose Lumen AI to untrusted users or untrusted data, which we do not recommend anyway.

## Issues found by our audit

Our security audit with Fable, described below, found six more issues in Panel. All are of medium severity, and all are fixed in 1.11.2, 1.10.2 and 1.9.6.

- When the session info endpoint was enabled with `--rest-session-info` or `session_history`, it listed session ids without authentication, and Panel did not check that a session belonged to the user connecting to it ([GHSA-4v47-xr5g-phqc](https://github.com/holoviz/panel/security/advisories/GHSA-4v47-xr5g-phqc)). Sessions are now bound to the user who created them and the endpoint requires authentication. On 1.9.6 the endpoint requires a login but not admin rights, so upgrade to 1.10.2 or 1.11.2 for the full fix.
- With `--oauth-refresh-tokens` and guest access enabled, another user's OAuth tokens could leak or be swapped in through `user_data` ([GHSA-8w8m-vpcr-jfr7](https://github.com/holoviz/panel/security/advisories/GHSA-8w8m-vpcr-jfr7)). Tokens are now bound to the user they were issued for.
- Apps that sync a DataFrame or Array parameter to the URL with `pn.state.location.sync` loaded a server file named in the URL ([GHSA-f4hp-c7jm-p858](https://github.com/holoviz/panel/security/advisories/GHSA-f4hp-c7jm-p858)). That exposed existing data files, and a pickle file already on the server at a known path would run code when loaded. URL values are no longer treated as file paths.
- A crafted path let `FileSelector` list directories outside its `root_directory` ([GHSA-44cr-qc94-4g5q](https://github.com/holoviz/panel/security/advisories/GHSA-44cr-qc94-4g5q)).
- The error message shown when a function-served app failed rendered the exception text as HTML, which allowed reflected cross-site scripting through a crafted link ([GHSA-2qjx-pj4r-pgfg](https://github.com/holoviz/panel/security/advisories/GHSA-2qjx-pj4r-pgfg)). Error text is now shown as plain text, and `Alert` has a new `escape` option.
- An unsigned `is_guest` cookie could replace a logged-in user's identity, which could get past an `authorize_callback` that blocks specific users ([GHSA-gfgq-cv3v-p4wc](https://github.com/holoviz/panel/security/advisories/GHSA-gfgq-cv3v-p4wc)). The cookie is now signed.

## Which version to install

Panel 1.10 and later require Python 3.12, so we patched three release lines:

- Python 3.12 or newer: **1.11.2**, or 1.10.2 if you're pinned to 1.10
- Python 3.10 or 3.11: **1.9.6**

For Lumen, install **1.4.1**, which requires Python 3.11 or newer.

Panel releases older than 1.9 won't be patched. All of these versions are on PyPI now, and on conda-forge as the builds complete. Packages on the Anaconda defaults channel will follow, but we don't have a date yet. Until they are available, defaults users should install from PyPI or conda-forge, or apply the workarounds above.

If you maintain a Docker image or a JupyterHub deployment that ships Panel, please rebuild it with one of these versions. We've already contacted the maintainers of several widely used images and are opening pull requests against them.

To check your own apps, we've published a [security review skill](https://github.com/holoviz-dev/holoviz-skills/tree/main/developing-with-holoviz/skills/security-review) in holoviz-skills. It walks a coding agent through your Panel or Lumen app and its deployment configuration, reports which of these issues apply, and tells you how to fix them. It ships with the other HoloViz skills, so you can [install it](https://github.com/holoviz-dev/holoviz-skills#installation) with `uvx holoviz-skills install developing`.

## What we're doing about it

The four outside reports reached us within about a week of each other. The vulnerabilities themselves are embarrassing for us, but the reports are a good sign: more people are looking closely at open source code, increasingly with the help of AI tools, and they took the trouble to report what they found privately so we could fix it first. We would much rather hear about these issues this way than from an attack.

It also told us that we can't rely on outside reports to find these problems. Before this release we ran a security audit of all HoloViz packages using Fable. It found the six issues listed above, which are fixed in these releases. We are also enabling automated security reviews powered by Kilo on our repositories, so that changes are checked for issues like these before they are merged. If anything else turns up, we will fix and disclose it the same way.

## Thanks

Thanks to @folbricht-ant at Anthropic, whose report on the Jupyter extension was found with Claude and came with a full reproduction, and to Bin Luo (UESTC), who independently reported the same issue a few days later. Thanks also to @NotAFlightRisk and @gistrec for the `Str` pane and OAuth reports, and to Dilanka Kaushal Hewage (@r3vpwnx) for the Lumen report. All of these were reported privately, which gave us time to ship the fixes before the details went public.

If you have questions about whether a deployment is affected, reply on [Discourse](https://discourse.holoviz.org), or report privately through GitHub's private vulnerability reporting (see our [security policy](https://github.com/holoviz/panel/security/policy)).
