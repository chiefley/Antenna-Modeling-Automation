"""Render the example's numerical tables to SVG without third-party packages."""

import csv
from pathlib import Path
import sys


COLORS = ("#147d92", "#b4541d", "#6251a1", "#477a3d")


def read(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def plot(path, title, xlabel, ylabel, curves, x_ticks, y_ticks):
    xmin, xmax = x_ticks[0], x_ticks[-1]
    ymin, ymax = y_ticks[0], y_ticks[-1]
    left, top, width, height = 85, 65, 610, 305

    def x(value):
        return left + width * (value - xmin) / (xmax - xmin)

    def y(value):
        return top + height * (ymax - value) / (ymax - ymin)

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 740 470">',
        '<rect width="740" height="470" fill="white"/>',
        '<g font-family="Segoe UI, sans-serif" fill="#223243" font-size="13">',
        f'<text x="85" y="33" font-size="22" font-weight="600">{title}</text>',
        f'<text x="390" y="420" text-anchor="middle">{xlabel}</text>',
        f'<text transform="translate(22 218) rotate(-90)" text-anchor="middle">{ylabel}</text>',
    ]
    for value in x_ticks:
        u = x(value)
        svg.extend((f'<path d="M {u:g},65 V 370" stroke="#dce4eb"/>',
                    f'<text x="{u:g}" y="393" text-anchor="middle">{value:g}</text>'))
    for value in y_ticks:
        v = y(value)
        svg.extend((f'<path d="M 85,{v:g} H 695" stroke="#dce4eb"/>',
                    f'<text x="73" y="{v+4:g}" text-anchor="end">{value:g}</text>'))
    svg.append('<rect x="85" y="65" width="610" height="305" fill="none" stroke="#506479"/>')
    for index, ((label, data), color) in enumerate(zip(curves, COLORS)):
        points = " ".join(f"{x(a):.2f},{y(max(ymin,b)):.2f}" for a,b in data)
        legend = 91 + index * 150
        svg.extend((f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.2"/>',
                    f'<path d="M {legend},448 h 20" stroke="{color}" stroke-width="3"/>',
                    f'<text x="{legend+27}" y="452">{label}</text>'))
    svg.append("</g></svg>")
    path.write_text("\n".join(svg), encoding="utf-8")


def main(directory):
    impedance = read(directory/"impedance.csv")
    plot(directory/"impedance.svg", "160 m feedpoint impedance", "Frequency (MHz)", "Impedance (ohms)",
         [(name, [(float(row["mhz"]), float(row[key])) for row in impedance])
          for name,key in (("Resistance","r_ohm"), ("Reactance","x_ohm"))],
         (1.8,1.85,1.9,1.95,2), (0,100,200,300,400))
    elevations = []
    for name, az in (("North",0),("South",180),("East",90),("West",270)):
        rows = read(directory/f"elevation-{az}.csv")
        elevations.append((name, [(90-float(row["theta"]),float(row["gain_dbi"])) for row in rows]))
    plot(directory/"elevation.svg", "Accepted-power elevation cuts at 1.830 MHz", "Elevation (degrees)",
         "Total gain (dBi; floor -35)", elevations, (0,15,30,45,60,75,90),
         (-35,-30,-20,-10,0,5))
    azimuths = []
    for el in (5,10,15,20):
        rows = read(directory/f"azimuth-{el}.csv")
        values = [((90-float(row["phi"]))%360,float(row["gain_dbi"])) for row in rows]
        values.append((360,values[0][1]))
        azimuths.append((f"{el} deg elev.", values))
    plot(directory/"azimuth.svg", "Accepted-power azimuth cuts at 1.830 MHz", "Compass azimuth (degrees)",
         "Total gain (dBi; floor -35)", azimuths, (0,60,120,180,240,300,360), (-35,-30,-20,-10,0,5))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
