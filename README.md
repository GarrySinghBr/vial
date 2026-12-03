# Vial

[![Latest release](https://img.shields.io/github/v/release/GarrySinghBr/vial?include_prereleases&label=release)](https://github.com/GarrySinghBr/vial/releases/latest)
[![CI](https://github.com/GarrySinghBr/vial/actions/workflows/ci.yml/badge.svg)](https://github.com/GarrySinghBr/vial/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Vial keeps your blood test results in one place and shows how they change over time. You give it the PDF reports from your lab, and it pulls out each result, lines them up by marker and date, and points out the ones worth asking your doctor about. It runs on your own computer, without an account or a cloud service.

[Download for Windows or macOS](https://github.com/GarrySinghBr/vial/releases/latest)

![Vial's overview for a celiac disease view, with notes on results worth a look, each marker's latest value and history, and a trend chart](docs/screenshots/overview.png)

<details>
<summary>More screenshots</summary>
<br>

| A marker's history, with life events marked | The summary for your doctor |
|---|---|
| ![Trend chart of one marker falling over two years, with a diet change and a supplement marked](docs/screenshots/marker.png) | ![Doctor summary with notes, life events and a table of every result by date](docs/screenshots/doctor-summary.png) |

</details>

## Features

- Import lab report PDFs. Each result is shown next to the original page so you can check it before saving. Reports Vial can't read can be typed in by hand.
- See every marker over time, across labs and years. When labs use different units, Vial converts them so results share one chart.
- Get notes when a result is out of range, or when it's still in range but has risen or fallen several times in a row, is close to a limit, or is far from your usual value.
- Record diet changes, medication, supplements and illness. They show up on every chart.
- Focus on the markers for a condition, such as celiac disease, iron, thyroid, kidney or cholesterol, or make your own list.
- Make a summary for your doctor with every result in one table. Print it, save it as a PDF, attach it to an email, or download it with the original reports.
- Export everything as a spreadsheet, or download a full backup.

## Install

Download the installer from the [latest release](https://github.com/GarrySinghBr/vial/releases/latest):

| System | File |
|---|---|
| Windows 10 or 11 | `Vial-<version>-windows-setup.exe` (installs for your user account, no administrator rights needed) |
| macOS with Apple silicon | `Vial-<version>-macos.dmg` (drag Vial to Applications) |

The installers aren't code-signed yet, so the first launch shows a warning. On Windows, choose More info, then Run anyway. On macOS, open System Settings, go to Privacy & Security, and choose Open Anyway.

Updating or uninstalling Vial doesn't delete your data.

<details>
<summary>Running Vial with Python instead</summary>
<br>

You need Python 3.11 or later and Git.

```bash
pip install https://github.com/GarrySinghBr/vial/releases/download/v0.3.0/vial_server-0.3.0-py3-none-any.whl
vial
```

This opens Vial in your web browser. It uses the same data folder as the desktop app.

</details>

## Supported reports

Vial reads PDFs that contain text, which is what most labs and patient portals provide. Reports from GDML in Ontario have a dedicated reader. Most other reports laid out as a table of results, in English, French or German, are read by a general reader. Scanned or photographed reports aren't supported yet; you can type those results in by hand.

Report parsing is a separate project, [vial-parser](https://github.com/GarrySinghBr/vial-parser). If your lab's reports aren't read correctly, please [open an issue](https://github.com/GarrySinghBr/vial-parser/issues/new/choose) describing the layout. Don't attach a real report.

## Privacy

Your results stay on your computer unless you export or share them. There's no account, no server and no analytics. Vial only accepts connections from your own computer, and rejects requests from websites open in your browser. All your data is in one folder, shown on the Your data page.

## Status

Vial is an early release. It works end to end and is used with real reports, but you may run into rough edges. Planned next are scanned and photographed reports, separate profiles for family members, and signed installers. The [changelog](CHANGELOG.md) lists what has changed in each release.

## Contributing

Bug reports and suggestions are welcome as [issues](https://github.com/GarrySinghBr/vial/issues). For building Vial from source and working on the code, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Disclaimer

Vial is a personal record-keeping tool. It isn't a medical device and doesn't give medical advice. Talk to a healthcare professional about your results.

## License

[MIT](LICENSE)
