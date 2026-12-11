# Demo flow check: lawyer

Asked through the chat agent on :3003, 11.12.2026 15:43. Test data only.

## PASS: When must we answer the court in 12 O 345/26?

- time: 12.5 s (first words after 7.5 s)
- tools: search_files({"query": "12 O 345/26 court"}), read_files({"ids": ["f_xmxph"], "question": "When must we answer the court in 12 O 345/26?")
- expected: 23.12|23 Dec|December 23, 03.02|3 Feb|February 3

> You must reply to the court in writing by December 23, 2026. The hearing is scheduled for February 3, 2027.

## PASS: Everything about Baufix

- time: 14.9 s (first words after 7.6 s)
- tools: search_files({"query": "Baufix"})
- expected: Schneider, Baufix

> You are in the middle of a legal dispute between **Schneider** (represented by Dr. J. Hartmann) and **Baufix GmbH** regarding a roof renovation.
> 
> Here is the situation:
> 
> *   **The Lawsuit:** The Landgericht Musterstadt served the lawsuit on December 9, 2026 (Case No. **12 O 345/26**). You must reply to the lawsuit in writing by **December 23, 2026**, and there is a mandatory court hearing on **February 3, 2027**.
> *   **Baufix's Demand:** Baufix rejected your claims for defects (Mängelrügen) and is demanding the full final invoice of **8,400.00 EUR** by **December 15, 2026**. They are threatening a counterclaim if you do not pay.
> *   **The Roof Damage:** An expert report from December 4, 2026, confirms moisture damage at the chimney penetration caused by a faulty seal, but notes the damage occurred on October 2, 2026.
> *   **Your Position:** In a meeting on December 11, you stated you will not pay the 8,400 EUR until the roof is fixed, despite the expert estimating repair costs at about 100 EUR.
> 
> **What you must do:**
> *   **By December 23, 2026:** Submit your written reply (Klageerwiderung) to the lawsuit.
> *   **By December 15, 2026:** Decide whether to pay the 8,400 EUR or prepare your defense against the counterclaim.
> *   **By December 18, 2026:** Review the list of defects (Mängelliste) based on the expert report.

## PASS: What did Mr Schneider say about paying?

- time: 3.4 s (first words after 2.0 s)
- tools: search_files({"query": "Mr Schneider paying"})
- expected: roof|Dach, 6.900|6,900|6900

> In the meeting on December 10th, Mr. Schneider stated that he will not pay the 8,400 euros demanded by Bufix until the roof is repaired. He noted that the expert estimated the repair cost at around 6,900 euros, so he intends to hold back payment. He also mentioned that Bufix must answer the court by December 23rd and asked them to send photos of the damage by Monday.

## PASS: Who is the witness for the water damage?

- time: 6.6 s (first words after 4.5 s)
- tools: search_files({"query": "water damage witness"}), read_files({"ids": ["f_6v7uu", "f_h2pfh"], "question": "Who is the witness for the water da)
- expected: Albers

> The witness for the water damage is your neighbor, **Petra Albers**.
> 
> According to the roof inspection report and the meeting notes, she was present on October 2nd when the water came through the chimney. The official report explicitly lists her as the witness ("Zeugin") for the damage.
> 
> **What to do:**
> *   Mr. Schneider has requested photos of the damage from Bufix by **Monday, December 14th**.
> *   Bufix must pay the **8,400 euros** by **December 15th**, provided the roof is fixed.
> *   The court must answer by **December 23rd**.

## PASS: Which contracts can we cancel, and by when?

- time: 7.0 s (first words after 4.5 s)
- tools: search_files({"query": "contracts cancel", "category": "contracts"}), read_files({"ids": ["f_3be2c", "f_hafyr"], "question": "Which contracts can be cancelled an)
- expected: 28.02|28 Feb|February 28

> You have two contracts you can cancel, but with different deadlines:
> 
> *   **Office Lease (Immobilien Ostkreuz GmbH):** You can terminate this agreement with a **three-month notice**. Since the lease started on March 1, 2026, you must send the written cancellation notice by **June 1, 2026**, to end the contract on September 1, 2026.
> *   **IT Service Agreement (ByteHelfer GmbH):** You can cancel this contract with a **one-month notice**. The contract runs until March 31, 2027, so you must send the cancellation notice by **February 28, 2027**, to end it on March 31, 2027.

## PASS: What did the team meeting decide?

- time: 3.1 s (first words after 2.1 s)
- tools: search_files({"query": "team meeting", "category": "meetings"})
- expected: (free answer)

> The team meeting decided that Bufix is demanding 8,400 euros by December 15th, but Mr. Schneider will not pay until the roof is repaired. The meeting also set a deadline for answering the court by December 23rd, and Mr. Schneider was asked to send photos of the damage by Monday.
