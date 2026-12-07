# Kerf Fit Comb

Kerf Fit Comb generates a laser-cut coupon with six open-ended slots and one reusable test key. The key slides into each slot in the plane of the sheet, so the fit tests the width independently of sheet thickness.

The comb is 90 × 24 mm. Each slot is 8 mm deep, and the key's tongue projects 6 mm and is drawn 10.00 mm wide.

## Generate the coupon

With Python 3.9 or later, run this command from the repository root.

```sh
python kerf_fit_comb.py --output-dir examples
```

Omit `--output-dir` to write both files to the current directory. The generator uses the Python standard library.

- The cut file contains two closed centreline contours at millimetre scale. [coupon.cut.svg](examples/coupon.cut.svg)
- The browser preview shows the same contours at the same scale with clearance labels and a 10 mm scale bar. [coupon.preview.svg](examples/coupon.preview.svg)

![Browser preview of the six-slot comb, clearance labels, test key, and 10 mm scale bar](docs/images/coupon-preview.png)

## Predicted fit

The generator assumes a 0.20 mm kerf. A centred cut removes 0.10 mm on each side of its path. Across two cuts, a drawn 10.00 mm tab narrows to 9.80 mm and a drawn 10.00 mm slot widens to 10.20 mm, leaving 0.40 mm of total clearance. [Ponoko's guide to designing for kerf](https://help.ponoko.com/en/articles/4442594-how-much-material-does-the-laser-burn-away)

Clearance is the predicted slot width minus the predicted tab width. Negative clearance means interference.

| Drawn slot width (mm) | Predicted slot width (mm) | Predicted clearance (mm) |
| ---: | ---: | ---: |
| 9.50 | 9.70 | −0.10 |
| 9.60 | 9.80 | 0.00 |
| 9.70 | 9.90 | +0.10 |
| 9.80 | 10.00 | +0.20 |
| 9.90 | 10.10 | +0.30 |
| 10.00 | 10.20 | +0.40 |

## Optional physical cut

Import the cut file at 1:1 and check that the drawn comb measures 90 × 24 mm. Select centreline cutting with machine kerf compensation disabled. Cut the comb and key from the same sheet. Keep the sheet's top face up and orient the slots as shown in the preview, then try the key from left to right. The actual fit will depend on the material and cutting settings.

![Top-view diagram showing the test key sliding into the slot with 0.40 mm of predicted total clearance](docs/images/key-fit.svg)

## Run the tests

```sh
python -B -m unittest discover -s tests -v
```
