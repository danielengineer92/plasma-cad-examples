# Motor plate from a script

`make_motor_plate.py` writes `motor-plate.cadpart`, a 70 × 70 × 6 mm aluminum NEMA 17 motor plate: plate, 1.5 mm edge fillet, a 22.5 mm pilot bore with four M3 holes on a 31 mm square, and four tension slots. It uses `cadpart.py`, a small helper that writes Plasma CAD's native JSON.

```sh
python make_motor_plate.py
```

Open the result in Plasma CAD 0.2.10. On the run used for the ad it rebuilt 4 features in 105.7 ms with none failed. `motor-plate.step` is the export, and `shot.png` is the app screenshot.
