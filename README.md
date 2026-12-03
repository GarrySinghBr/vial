<h1>Vial</h1>

<p>
  <a href="https://github.com/GarrySinghBr/vial/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/GarrySinghBr/vial?include_prereleases&label=release"></a>
  <a href="https://github.com/GarrySinghBr/vial/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/GarrySinghBr/vial/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
</p>

**Your lab results, as one history you can actually follow.**

Every blood test arrives as another PDF in another lab's format. Vial reads them, lines every result up over time, tells you when something is quietly drifting, and turns it all into one page for your doctor. It runs on your computer: no account, no cloud.

<p>
  <a href="https://github.com/GarrySinghBr/vial/releases/latest"><strong>Download for Windows or macOS</strong></a>
</p>

![The overview, focused on a celiac disease view: what's worth a look, every marker with its range and history, and a featured trend with life events](docs/screenshots/overview.png)

## What Vial does

**Reads your reports.** Drop in the PDF from your lab. Vial pulls out every result, then shows each one beside the original page so you can check it before it joins your history. If your lab's format isn't supported yet, type the results in by hand.

**Keeps one history across every lab.** Results from different labs and years line up marker by marker, with units converted where labs differ, so a value in mg/dL from one lab and mmol/L from another land on the same chart.

**Notices what a single report can't.** A lab flags a result only when it's outside the range. Vial also looks at your history and points out a marker that has risen steadily for several tests, one closing in on a limit, or one far from your usual value.

**Puts your life on the chart.** Note when you changed your diet, started a supplement or were ill, and it appears on every trend, so you can see what came before a change.

![A marker's trend, falling over two years after a gluten-free diet started, with an iron supplement shaded](docs/screenshots/marker.png)

**Focuses on what matters to you.** Views narrow everything to the markers for a condition: celiac disease, iron, blood sugar, cholesterol, kidney, liver, thyroid or a full blood count. Or pick your own. Each marker comes with a short plain-language note on what it measures.

**Brings it all to your doctor.** One summary replaces the stack of reports: every result side by side by date, what changed, what's worth a look, and your life events. Print it, save it as a PDF, attach it to an email from your own mail app, or download everything as a zip with the original reports.

![The doctor summary: what's worth a look, life events, and every marker in one table with a column per report](docs/screenshots/doctor-summary.png)

**Stays yours.** Export everything to a spreadsheet or download a full backup at any time.

## Install

Get the installer for your system from the [latest release](https://github.com/GarrySinghBr/vial/releases/latest).

| | |
|---|---|
| **Windows 10 or 11** | `Vial-<version>-windows-setup.exe`. Installs for your account; no administrator rights needed. |
| **macOS** (Apple silicon) | `Vial-<version>-macos.dmg`. Drag Vial to Applications. |

The installers aren't code-signed yet, so the first launch shows a warning. On Windows, choose **More info**, then **Run anyway**. On macOS, open **System Settings → Privacy & Security** and choose **Open Anyway**.

Updating keeps your data, and so does uninstalling.

<details>
<summary>Run it with Python instead</summary>

Requires Python 3.11 or later and Git.

```bash
pip install https://github.com/GarrySinghBr/vial/releases/download/v0.3.0/vial_server-0.3.0-py3-none-any.whl
vial
```

`vial` opens Vial in your browser and uses the same data as the desktop app.

</details>

## Which reports work

Vial reads text PDFs, the kind most labs and patient portals provide.

- **Read with a dedicated template:** GDML reports (Ontario, Canada).
- **Read by the general table reader:** most reports laid out as a results table, in English, French or German.
- **Not yet:** scanned or photographed reports. Enter those by hand for now.

Parsing is done by [vial-parser](https://github.com/GarrySinghBr/vial-parser). If your lab's reports don't read well, [let us know](https://github.com/GarrySinghBr/vial-parser/issues/new/choose), describing the layout without attaching a real report.

## Privacy

Your results never leave your computer unless you export or share them yourself. There's no account, no server and no tracking. Vial only answers requests from this computer, and refuses requests from websites open in your browser. Your data lives in one folder, shown on the **Your data** page.

## Status

Vial is a developer preview: it works end to end and is used with real reports, but expect rough edges. Coming next: scanned and photographed reports, profiles for family members, and signed installers. See the [changelog](CHANGELOG.md) for what's new.

## Contributing

Bug reports and ideas are welcome as [issues](https://github.com/GarrySinghBr/vial/issues). To build Vial or work on the code, see [CONTRIBUTING.md](CONTRIBUTING.md).

---

Vial is a personal record-keeping tool, not a medical device, and doesn't give medical advice. Talk to a healthcare professional about your results.

Released under the [MIT License](LICENSE).
