# Demo flow check: lawyer

Asked through the chat agent on :3005, 11.12.2026 16:08. Test data only.

## PASS: When must we answer the court in 12 O 345/26?

- time: 4.4 s (first words after 3.3 s)
- tools: search_files({"query": "12 O 345/26 court"}), read_files({"ids": ["f_xmxph"], "question": "When must we answer the court in 12 O 345/26?")
- expected: 23.12|23 Dec|December 23, 03.02|3 Feb|February 3

> You must reply to the court in writing by December 23, 2026 (two weeks after the lawsuit was served on December 9, 2026). There is also a mandatory oral hearing scheduled for Wednesday, February 3, 2027.

## CHECK: Everything about Baufix

- time: 10.7 s (first words after 5.0 s)
- tools: search_files({"query": "Baufix"})
- expected: Schneider, Baufix; missing: Schneider

> **"Mängelrügen zurück: Schlussrechnung 8.400,00 EUR"** (from Roth & Partner Rechtsanwälte mbB) says Baufix is rejecting your defect claims and demanding you pay the final invoice of 8,400 EUR by **15.12.2026**, or they will file a counterclaim.
> 
> **"Roof Inspection Report: Moisture Damage"** (from Sachverständiger Dipl.-Ing. K. Lorenz) confirms the expert found moisture damage at the chimney penetration and estimated repair costs at 6,900 EUR (brutto).
> 
> **"Team meeting: Hartmann Law Office"** (from Dr. J. Hartmann) notes that Baufix is expected to file a counterclaim for 8,400 EUR, and your team must evaluate the expert report and create a defect list by **18.12.2026**.
> 
> **"Court Order: Service of Lawsuit"** (from Landgericht Musterstadt) requires you to reply to the lawsuit in writing by **23.12.2026** and sets a mandatory hearing for **03.02.2027**.
> 
> **"Service Agreement: ByteHelfer GmbH"** (from ByteHelfer GmbH) is unrelated to Baufix; it is your IT service contract with ByteHelfer GmbH, which must be terminated by **28.02.2027** if you wish to cancel it.

## PASS: What did Mr Schneider say about paying?

- time: 2.8 s (first words after 1.8 s)
- tools: search_files({"query": "Mr Schneider paying"})
- expected: roof|Dach, 6.900|6,900|6900

> Mr. Schneider said he will not pay the 8,400 euros demanded by Bufix until the roof is fixed, noting that the expert estimate is around 6,900 euros. He plans to answer the court by December 23rd and asked that the photos of the damage be sent by Monday, December 14th.

## PASS: Who is the witness for the water damage?

- time: 4.9 s (first words after 3.4 s)
- tools: search_files({"query": "water damage witness"}), read_files({"ids": ["f_6v7uu", "f_h2pfh"], "question": "Who is the witness for the water da)
- expected: Albers

> The witness for the water damage is **Petra Albers**, the neighbor who saw the water on October 2nd. This is confirmed in the **Roof Inspection Report** by expert K. Lorenz, which explicitly lists her as the witness ("Zeugin").
> 
> According to the **Roof Case Meeting**, your neighbor Petra Albers can serve as a witness for the incident. The case involves a claim of 8,400 euros from Bufix, and you need to send photos of the damage by December 14th.

## PASS: Which contracts can we cancel, and by when?

- time: 4.7 s (first words after 3.2 s)
- tools: search_files({"query": "contracts", "category": "contracts"}), read_files({"ids": ["f_3be2c", "f_hafyr"], "question": "Which contracts can be cancelled an)
- expected: 28.02|28 Feb|February 28

> You have two contracts you can cancel:
> 
> - **Commercial Lease Agreement: Office Space** (from Immobilien Ostkreuz GmbH): You can terminate this lease with a three-month notice until the end of a calendar quarter; the notice must be in writing.
> - **Service Agreement: ByteHelfer GmbH** (from ByteHelfer GmbH): You can cancel this IT service contract with one-month notice until the end of the current term; the cancellation must be sent no later than 28 February 2027.

## PASS: What did the team meeting decide?

- time: 2.4 s (first words after 1.7 s)
- tools: search_files({"query": "team meeting", "category": "meetings"})
- expected: (free answer)

> The team meeting decided to hold back payment on the 8,400 euro claim from Bufix until the roof is fixed, and to answer the court by December 23rd. You need to send the photos of the damage by Monday.
