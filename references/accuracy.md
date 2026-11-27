# Registration, feature fitting and evidence

## Start with the smallest adequate acquisition

For an engineered part with recognizable primitives, use a few intentional views and early caliper measurements. Cover the specific mating geometry, underside, holes, recess floor and transitions. An oblique often reveals which contour belongs to a step. A depth gauge or caliper depth rod is faster when a dark recess floor is hard to resolve. If the user supplies a radius or thickness, keep its measurement location explicit.

For a new calibrated setup, use a flat reference with checked X and Y distances and distributed points. On the supplied mat the target centers, in millimeters, are A (0, 0), B (200, 0), C (200, 140), D (0, 140), E (100, 0), F (200, 70), G (100, 140) and H (0, 70). X increases to the right, Y increases up the page, and the grid interval is 10 mm. Check both 100 mm bars on the print. Reprint if the output was rescaled. If using a print with small measured scale differences, use the measured scale on each axis and record it. For an existing mat, use its documented or measured coordinates. ChArUco and AprilTags are options for repeatable automatic detection on a board with a known layout. [OpenCV ChArUco tutorial](https://github.com/opencv/opencv/blob/4.x/doc/tutorials/objdetect/charuco_detection/charuco_detection.markdown) · [AprilTag project](https://github.com/AprilRobotics/apriltag)

Six to eight intentional views can be enough for a simple parametric part. For complex freeform geometry or poorly constrained poses, use a dense overlapping image set and consider COLMAP. Move the camera around a stationary object and scene. If a turntable is used, isolate the rotating object with masks or a turntable-aware workflow to track the rotating surface separately from the stationary background. Treat a flipped underside as a separate rigid capture until stable features or known targets align it. Preserve a physical scale when moving from a point cloud to CAD. Start with a simple camera model and inspect coverage and reprojection errors before adding distortion parameters. [COLMAP tutorial](https://colmap.github.io/tutorial.html) · [COLMAP camera-model FAQ](https://github.com/colmap/colmap/blob/main/doc/faq.rst)

## Intake and calibration in Codex

Run the capture helper with Python 3.11 or later. Pillow enables contact sheets, `pillow-heif` adds HEIC decoding when the platform cannot already decode it, and ExifTool supplies Apple MakerNotes. Missing optional tools leave the corresponding evidence unavailable and are reported in the output.

```sh
python scripts/inspect_captures.py /path/to/captures --out /path/to/analysis
```

Read `capture-manifest.json` and the numbered contact sheets, starting with `contact-sheet-01.jpg`, in the analysis directory.

Inspect the orientation-corrected view and use the same pixel convention for landmarks, overlays and camera intrinsics. The helper excludes GPS and reports Apple inclination when a finite acceleration vector has a plausible magnitude. Other devices may supply useful orientation data through a capture app or sidecar. Leave unavailable values blank. In the Play-Doh test only the original camera import among the six samples retained the acceleration vector. [Apple sharing guide](https://support.apple.com/guide/iphone/share-photos-and-videos-iphf28f17237/27/ios/27) · [ExifTool Apple tags implementation](https://github.com/exiftool/exiftool/blob/master/lib/Image/ExifTool/Apple.pm)

Count decodable tags separately from the visible ones. For misses, inspect full-resolution local crops and choose visible identified grid intersections or tag corners as fallback correspondences. Use spread, known coordinates, a stable reference and independent checks. Reject numerically fragile or ambiguous poses. Report marker coverage, per-view reprojection error and an independent dimensional check when possible. A low residual measures consistency with the chosen image references. Absolute accuracy also depends on print scale, lens distortion, obliquity and endpoint placement.

## Check device angles against the mat

Use the acute angle between the phone plane and a level reference in degrees. A parallel phone reads 0° and an upright phone reads 90°. A still gravity vector in device axes with z normal to the screen gives `degrees(atan2(hypot(gx, gy), abs(gz)))`. For other orientation fields, confirm the units, axis definitions, rotation order and zero reference from the device or app documentation. Convert to the same plane angle and retain the raw value. Image rotation metadata only establishes pixel orientation. [Android position sensors](https://developer.android.com/develop/sensors-and-location/sensors/sensors_position)

Independently estimate camera tilt from at least four well-spread non-collinear mat points using known intrinsics and distortion for that lens and image crop. Use additional points to check the pose when available. If `R` maps mat coordinates to camera coordinates, the mat normal in camera axes is `n = R[:, 2]`. The optical-axis tilt from the mat normal is `degrees(atan2(hypot(n[0], n[1]), abs(n[2])))`. This estimates phone-to-mat tilt when the lens axis is perpendicular to the phone plane. A level table makes that a check against gravity-referenced tilt. Report which reference was used. With uncalibrated intrinsics, use the image to flag a plausibility issue or describe the view qualitatively. [OpenCV pose computation](https://docs.opencv.org/4.x/d5/d1f/calib3d_solvePnP.html)

For an unfamiliar device, compare a near-parallel view and an oblique view on the same flat mat when available. This checks both the zero convention and whether the reported value follows changes in tilt. Report the metadata and image estimates separately with their difference and available uncertainty. If they disagree beyond the evidence, leave the metadata angle unverified and use the validated image pose. A tilted table, motion, lens-to-phone alignment or incomplete calibration can explain a mismatch. The preserved Play-Doh photo gave 8.4° from Apple metadata and 7.4° from the mat fit. It checks one view and one device.

## Fit geometry rather than silhouettes alone

Record the physical source and uncertainty of each dimension. An example set of fields is `feature, value_mm, source, datum, observations, status`. Distinguish direct measurement, fitted geometry, design allowance and unknown. Use tangent-continuous blends where the physical feature warrants them, and discrete steps or sharp edges where they are visible. For an assembled object, choose separate parameter sets and datums for each part. Preserve geometry beyond the image mask when supported by another measurement.

For a small set of engineered-part photos, calibrate first, fit the gross profile from silhouette and a few real dimensions, and fit local rings, steps and edge curves using their projected pixel distances from annotated image points. Use robust loss and reject grossly inconsistent annotations. Use a known feature center, width or diameter as a separate check in the held-out view. Validate recess depth with an oblique or a depth measurement. A top-view silhouette can agree closely while the depth is poorly determined.

## Ask for the measurements that change the result

Review shadowed or partly hidden features, fitted values at a parameter bound, features that disagree across views, and sensitive mating dimensions. Use the intended outcome to rank them. For a faithful copy of the Play-Doh exterior, mark the ring top and recess floor in the oblique view or a section and ask for depth with a caliper depth rod referenced to the ring. Mark the inner and outer edges of the flat ring for its radial width. In the side view, mark the lid top, lid underside and continuous step so lid height and step offset have distinct datums. Ask for the depth of the bottom recess from the standing ring if the bottom needs to match. A replica of an existing joint needs its mating surfaces measured. For a newly requested joint, record the chosen clearance and wall thickness as design allowances and identify the physical fit test separately.

Observed in the Play-Doh test:

- One held-out view had 99.5% silhouette overlap with the first model. The user spotted a missing exterior step and missing bottom detail. Adding photo landmarks for the continuous step and the recess ring corrected both in the next revision.
- Photos yielded a plausible exterior, yet the guessed 1.9 mm lid recess became 7.0 mm after direct measurement. The 4.4 mm ring, 7.0 mm lid height and 6.8 mm offset from the lid underside to the step became constraints with explicit datums.
- The same appearance fit can support a display model, while moving parts require separate cavity, taper, clearance and assembly checks. The appearance benchmark and the fit check answer different questions.

## Mark physical measurements on the photos

Attach the annotated photo in the same message as the request. Work on a copy or place a drawing overlay on the original photo. Crop close enough to read the labels while keeping the reference surfaces visible. Use distinct colors or callouts when arrows would cross. Mark the actual contacts of the tool. A diameter crosses the center between opposite edges. A depth starts at a reference plane and runs perpendicular to it. A compact section sketch can show a recessed reference or endpoint that the camera cannot see.

For a cup, mark A across the two outer rim edges in the overhead photo and specify the outside jaws of a caliper. For B, mark the center of the floor in the overhead view. In a side section, draw the perpendicular from the underside of a straightedge resting on the rim to the center of the inside floor. Ask for A and B in millimeters using the same labels as the graphic.

## Suggest targeted photos for a revision

Use the comparison against the original images to decide what to request alongside the first model. For each significant gap, describe the visible feature, what limits the current fit, and how to frame a better shot. Keep the request to views or measurements that can improve the next revision. Use a numbered photo or marked crop to locate a feature when helpful.

- If the handle opening in a cup is foreshortened or partly hidden by the body, request a close-up perpendicular to the plane of the handle loop. Keep the entire opening and both joins sharp and visible. Add a top-down close-up if the width of the handle strap remains uncertain. Keep the scale reference visible and in the feature plane when taking dimensions from the close-up.
- If a recess rim is visible but the floor is lost in shadow or nearly edge-on, request a low oblique close-up with diffuse light showing the rim, wall and floor together. Ask for depth from the standing surface with a depth rod if depth remains ambiguous from the available views.

## GitHub findings and tool selection

- The official Awesome GitHub Copilot index points to **freecad-scripts**. Its reusable pattern is typed parametric properties, recompute and checks on the resulting shape. Use those ideas when FreeCAD is already part of the project. The searched skills index returned no photogrammetry or OpenSCAD entry. The skill’s image registration and measurement path is independent of FreeCAD. [Awesome GitHub Copilot skills index](https://github.com/github/awesome-copilot/blob/main/docs/README.skills.md) · [freecad-scripts parametric reference](https://github.com/github/awesome-copilot/blob/main/skills/freecad-scripts/references/parametric-objects.md)
- CadQuery gives the same script-first reuse for assemblies and numerical reimport checks via Open Cascade. Use the working kernel already selected by the project. [CadQuery repository](https://github.com/cadquery/cadquery) · [CadQuery assembly export](https://cadquery.readthedocs.io/en/stable/assy.html)
- Point2CAD shows how surface primitives and joining curves can reconstruct a B-Rep from an existing point cloud. CAD-Recode generates sketch/extrude programs from point data. Treat these as candidate geometry for an existing dense scan if simple feature fitting is inadequate. Confirm features, dimensions and topology against the evidence before using the result. [Point2CAD source](https://github.com/prs-eth/point2cad) · [CAD-Recode paper](https://openaccess.thecvf.com/content/ICCV2025/papers/Rukhovich_CAD-Recode_Reverse_Engineering_CAD_Code_from_Point_Clouds_ICCV_2025_paper.pdf)
