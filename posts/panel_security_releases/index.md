---
title: "Panel security releases: 1.11.2, 1.10.2 and 1.9.6"
date: "2026-12-01"
description: "Three security fixes, including a High-severity issue in a Jupyter extension that is on by default wherever Panel is installed alongside Jupyter. Upgrade, or disable the extension."
author: "Philipp Rudiger"
categories: [release, panel, security]
---

Today we released Panel 1.11.2, 1.10.2 and 1.9.6. They fix three security issues that were reported to us privately over the past week. One of them is serious enough that I'd like everyone who runs Jupyter with Panel installed to act on it today, either by upgrading or by turning off a single extension.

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

## Which version to install

Panel 1.10 and later require Python 3.12, so we patched three release lines:

- Python 3.12 or newer: **1.11.2**, or 1.10.2 if you're pinned to 1.10
- Python 3.10 or 3.11: **1.9.6**

Releases older than 1.9 won't be patched. All three versions are on PyPI and conda-forge now. The Anaconda defaults channel will follow later. Until it does, defaults users should apply the workaround above.

If you maintain a Docker image or a JupyterHub deployment that ships Panel, please rebuild it with one of these versions. We've already contacted the maintainers of several widely used images and are opening pull requests against them.

## What we're doing about it

All of these reports reached us within about a week of each other. The vulnerabilities themselves are embarrassing for us, but the reports are a good sign: more people are looking closely at open source code, increasingly with the help of AI tools, and they took the trouble to report what they found privately so we could fix it first. We would much rather hear about these issues this way than from an attack.

It also told us that we can't rely on outside reports to find these problems. We have started a security audit of all HoloViz packages using Fable, and we are enabling automated security reviews powered by Kilo on our repositories, so that changes are checked for issues like these before they are merged. We expect the audit to turn up more issues, and we will fix and disclose them the same way.

## Thanks

Thanks to @folbricht-ant at Anthropic, whose report on the Jupyter extension was found with Claude and came with a full reproduction, and to Bin Luo (UESTC), who independently reported the same issue a few days later. Thanks also to @NotAFlightRisk and @gistrec for the `Str` pane and OAuth reports. All of these were reported privately, which gave us time to ship the fixes before the details went public.

If you have questions about whether a deployment is affected, reply on [Discourse](https://discourse.holoviz.org), or report privately through GitHub's private vulnerability reporting (see our [security policy](https://github.com/holoviz/panel/security/policy)).
