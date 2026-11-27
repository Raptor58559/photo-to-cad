# Photo to CAD

A Codex skill for reconstructing engineered parts from photos or scans. It guides photo capture, identifies dimensions worth checking by hand, and helps produce editable CAD, STEP assemblies, and print-ready meshes.

## Install and start

```sh
git clone https://github.com/Raptor58559/photo-to-cad.git ~/.codex/skills/photo-to-cad
```

Invoke `$photo-to-cad` and describe what the part needs to do and what it needs to fit. Tell the skill whether you want STEP for CAD, STL for slicing, or both. Share your existing original photos if you have them. The skill can use photos from different devices and checks available tilt readings against the reference mat.

## Print the reference mat

- Download [A4](assets/reference-mat-a4.pdf) or [US Letter](assets/reference-mat-letter.pdf).
- Print in landscape at **Actual Size / 100%**. Turn off **Fit to Page**.
- Measure both 100 mm bars from tick center to tick center. Reprint at actual size if the print dialog scaled the page.
- Lay the sheet flat and keep several labeled targets visible in each measurement photo. Use a level table when comparing the photo-derived tilt with a phone's level reading.

## Workflow

When the skill needs a physical measurement, it sends a marked-up photo showing where to measure and suggests a tool. It traces features such as handles and openings across several angles, then compares the exported model with the same photo traces. After the first model, it points out uncertain features and describes the specific photos or measurements that would improve a revision. If precise fit or movement matters, it can propose a gauge or a small interface sample before the full print. Slicer projects and geometry changes for easier printing are optional.

The scripts run locally with Python 3.11 or later. Pillow enables contact sheets, ExifTool can read selected metadata, and CAD or slicing requires an appropriate local tool. See [measurement and calibration](references/accuracy.md) and [assembly and printing](references/print-and-assembly.md).
