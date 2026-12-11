"""Render a synthetic German official letter as a PNG (test data for vision OCR)."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

out = sys.argv[1]
W, H = 1240, 1754  # A4 at 150 dpi
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
F = "/System/Library/Fonts/Supplemental/Arial.ttf"
f, fb, fs = ImageFont.truetype(F, 26), ImageFont.truetype(F, 30), ImageFont.truetype(F, 20)

lines = [
    (fs, 90, "Finanzamt Berlin-Mitte/Tiergarten · Neue Jakobstraße 6-7 · 10179 Berlin"),
    (f, 160, "Herrn"), (f, 195, "Max Mustermann"), (f, 230, "Beispielweg 12"), (f, 265, "10115 Berlin"),
    (f, 360, "Steuernummer: 27/123/45678          Datum: 28.11.2026"),
    (f, 400, "Aktenzeichen: ESt 2025-0815"),
    (fb, 480, "Erinnerung: Abgabe der Einkommensteuererklärung 2025"),
    (f, 560, "Sehr geehrter Herr Mustermann,"),
    (f, 610, "für das Kalenderjahr 2025 liegt uns Ihre Einkommensteuererklärung"),
    (f, 645, "noch nicht vor. Bitte reichen Sie die Erklärung bis spätestens"),
    (fb, 690, "15. Januar 2027"),
    (f, 740, "über ELSTER ein. Geht die Erklärung nicht fristgerecht ein, kann ein"),
    (f, 775, "Verspätungszuschlag von mindestens 25,00 Euro je angefangenem Monat"),
    (f, 810, "festgesetzt werden (§ 152 AO)."),
    (f, 870, "Rückfragen: Frau Schneider, Telefon 030 9024-1234."),
    (f, 940, "Mit freundlichen Grüßen"),
    (f, 975, "Im Auftrag"),
    (f, 1010, "Schneider"),
]
for font, y, t in lines:
    d.text((110, y), t, fill=(20, 20, 20), font=font)
# Make it look like a phone scan: slight rotation and blur.
img = img.rotate(0.8, fillcolor="white", resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.6))
img.save(out)
print(out)
