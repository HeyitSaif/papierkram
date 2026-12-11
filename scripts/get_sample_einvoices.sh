#!/bin/zsh
# Download 8 public sample German e-invoices (ZUGFeRD 2.0 / EN 16931, PDF with embedded XML) into
# demo-data-plus/downloaded-einvoices/. Source: github.com/ZUGFeRD/corpus, Apache-2.0 (licence copied to demo-data-plus/LICENSES/).
# Invented sellers and buyers; invoice dates are from 2018-2020, so they test "old, already settled" invoices.
set -e
ROOT=${0:A:h:h}; D=$ROOT/demo-data-plus/downloaded-einvoices; L=$ROOT/demo-data-plus/LICENSES
mkdir -p $D $L
B=https://raw.githubusercontent.com/ZUGFeRD/corpus/master/ZUGFeRDv2/correct/intarsys/EN16931
for f in Einfach Physiotherapeut Miete Kraftfahrversicherung_Bruttopreise Betriebskostenabrechnung Gutschrift \
         Rechnungskorrektur Haftpflichtversicherung_Versicherungssteuer; do
  curl -sSfL -o "$D/zugferd_$f.pdf" "$B/zugferd_2p0_EN16931_$f.pdf"
done
curl -sSfL -o "$L/LICENSE-zugferd-corpus.txt" https://raw.githubusercontent.com/ZUGFeRD/corpus/master/LICENSE
ls -l $D
