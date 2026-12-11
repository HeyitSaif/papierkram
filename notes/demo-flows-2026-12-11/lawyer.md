# Demo flow check: lawyer

Asked through the chat agent on :3005, 11.12.2026 15:54. Test data only.

## PASS: When must we answer the court in 12 O 345/26?

- time: 5.8 s (first words after 4.8 s)
- tools: search_files({"query": "12 O 345/26 court"}), read_files({"ids": ["f_xmxph"], "question": "When must we answer the court in 12 O 345/26?")
- expected: 23.12|23 Dec|December 23, 03.02|3 Feb|February 3

> You must reply to the court in writing by December 23, 2026 (two weeks after the lawsuit was served on December 9, 2026). There is also a mandatory oral hearing scheduled for Wednesday, February 3, 2027.

## PASS: Everything about Baufix

- time: 10.8 s (first words after 5.7 s)
- tools: search_files({"query": "Baufix"})
- expected: Schneider, Baufix

> **"Mängelrügen zurück: Schlussrechnung 8.400,00 EUR"** (Roth & Partner Rechtsanwälte) is telling Baufix that your objections to the roof work are rejected and demanding you pay the final bill of 8,400 EUR by **15 December 2026**, or they will file a counterclaim.
> 
> **"Roof Inspection Report: Moisture Damage"** (Dipl.-Ing. K. Lorenz) confirms the expert found moisture damage at the chimney penetration and states that repairs cost about 6,900 EUR (brutto), which aligns with the 8,400 EUR invoice.
> 
> **"Team meeting: Hartmann Law Office"** (Dr. J. Hartmann) notes that Baufix is expected to file a counterclaim for 8,400 EUR, and your team must evaluate the expert report and create a list of defects by **18 December 2026**.
> 
> **"Court Order: Service of Lawsuit"** (Landgericht Musterstadt) requires you to reply to the lawsuit in writing within two weeks of receipt (by **23 December 2026**) and sets a mandatory oral hearing for **03 February 2027**.
> 
> **"Roof Case Meeting: Mr. Schneider"** (voice memo) records your position: you refuse to pay until the roof is fixed, and you have noted that your neighbor, Petra Albers, can serve as a witness.

## CHECK: What did Mr Schneider say about paying?

- time: 3.1 s (first words after 2.0 s)
- tools: search_files({"query": "Mr Schneider paying"})
- expected: roof|Dach, 6.900|6,900|6900; missing: 6.900|6,900|6900

> Mr. Schneider said he will not pay the 8,400 euros demanded by Bufix until the roof is fixed. He plans to answer the court by December 23rd and has asked that the photos of the damage be sent by Monday, December 14th.

## PASS: Who is the witness for the water damage?

- time: 6.4 s (first words after 4.3 s)
- tools: search_files({"query": "water damage witness"}), read_files({"ids": ["f_6v7uu", "f_h2pfh"], "question": "Who is the witness for the water da)
- expected: Albers

> The witness for the water damage is **Petra Albers**, your neighbor, who saw the water on October 2nd, 2026. This is confirmed in the **Roof Inspection Report** by expert K. Lorenz, which explicitly lists her as the witness ("Zeugin").
> 
> **What to do:**
> *   Send the photos of the damage to Mr. Schneider by **Monday (2026-12-14)**.
> *   Pay the 8,400 euros to Bufix by **2026-12-15**.
> *   Answer the court by **2026-12-23**.

## PASS: Which contracts can we cancel, and by when?

- time: 5.5 s (first words after 4.0 s)
- tools: search_files({"query": "contracts", "category": "contracts"}), read_files({"ids": ["f_3be2c", "f_hafyr"], "question": "Which contracts can be cancelled an)
- expected: 28.02|28 Feb|February 28

> You have two contracts you can cancel:
> 
> - **Commercial Lease Agreement: Office Space** (from Immobilien Ostkreuz GmbH): You can terminate it with a three-month notice at the end of a calendar quarter; the notice must be in writing.
> - **Service Agreement: ByteHelfer GmbH** (from ByteHelfer GmbH): You can cancel it with one-month notice at the end of the current term; the cancellation must be submitted no later than **28.02.2027**.

## PASS: What did the team meeting decide?

- time: 2.8 s (first words after 2.0 s)
- tools: search_files({"query": "team meeting", "category": "meetings"})
- expected: (free answer)

> The team meeting decided to hold back payment of 8,400 euros to Bufix until the roof is fixed, and to answer the court by December 23rd. You also need to send the photos of the damage by Monday.
