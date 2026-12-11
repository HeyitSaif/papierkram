# Demo flow check: expat

Asked through the chat agent on :3003, 11.12.2026 15:35. Test data only.

## PASS: What have you prepared for me?

- time: 26.2 s (first words after 18.4 s)
- tools: manage_draft({"action": "list"})
- expected: 63,08|63.08, Krankenkasse, 12.01|12 Jan|January 12

> You have three prepared cards:
> 
> 1. **Pay-invoice (ready)**: Pay 63.08 € to Beitragsservice for the Broadcasting Fee reminder dated 10.11.2026. This is due on 2026-12-15.
> 2. **Reply-letter (blocked)**: A letter to Krankenkasse Spree is ready but blocked. You need to send your latest payslip and a passport photo by 2026-12-18.
> 3. **Appointment-checklist (ready)**: You have an appointment on 12.01.2027 with the Landesamt für Einwanderung Berlin. You have 4 of 7 documents ready, but you still need a passport photo and the last three payslips.
> 
> To proceed with the first card (payment), you would press the **Approve** button. For the second card (letter), you would need to **Edit** it to fill in the missing details before sending. The third card is already ready for your appointment.

## CHECK: What do I have to do before Christmas?

- time: 13.6 s (first words after 7.0 s)
- tools: get_deadlines({"to": "2026-12-24"})
- expected: 63,08|63.08, 15.12|15 Dec|December 15; missing: 15.12|15 Dec|December 15

> You have six tasks due before Christmas:
> 
> - **Dec 15**: Pay 63.08 EUR broadcasting fee (**Payment Reminder: Broadcasting Fee**)
> - **Dec 15**: Hand over the building management key (**Heating repair notice**)
> - **Dec 16**: Complete heating repair and water pipe inspection (**Heating repair notice**)
> - **Dec 16**: Schedule a plumber visit (**Voice memo: German letters before Christmas**)
> - **Dec 18**: Submit income proof and passport photo (**Request for Income Proof**)
> - **Dec 18**: Submit health insurance request (**Voice memo: German letters before Christmas**)

## PASS: Did I pay the Rundfunkbeitrag?

- time: 14.8 s (first words after 4.6 s)
- tools: search_files({"query": "Rundfunkbeitrag", "category": "bills"})
- expected: no|not, 63,08|63.08

> No, you have not paid the Rundfunkbeitrag yet.
> 
> According to the **Payment Reminder: Broadcasting Fee** (dated 2026-11-10), the Beitragsservice has not received your payment for the period from September to November 2026. They have added an 8 Euro surcharge, bringing the total due to **63.08 Euro**. You must make the payment by **December 15, 2026**.
> 
> Your November bank statement confirms no payment was received. A draft card is already prepared for you to pay the 63.08 Euro to the Beitragsservice.

## PASS: What do I need for my Blue Card appointment, and what's missing?

- time: 15.9 s (first words after 6.5 s)
- tools: search_files({"query": "Blue Card appointment"}), read_files({"ids": ["f_tqi43", "f_5m3wr"], "question": "What documents are needed for the B)
- expected: photo, passport

> For your Blue Card interview on **January 12, 2027**, the Berlin State Office for Migration requires you to bring these **7 original documents**:
> 
> 1.  Valid passport
> 2.  Current biometric passport photo
> 3.  Employment contract
> 4.  Rental contract or confirmation from the landlord
> 5.  Registration confirmation (Anmeldebestätigung)
> 6.  Proof of health insurance
> 7.  The last three payslips
> 
> **What is missing:**
> According to your voice memo and the prepared checklist, you are currently missing **the biometric passport photo** and **the last three payslips**. You have prepared a draft checklist for the appointment, but you still need to obtain the photo and the documents.
> 
> **Important Note:**
> You also have a separate request from **Krankenkasse Spree** (Health Insurance). They need a **current payslip** and a **passport photo for your health card** by **December 18, 2026**. You have a draft letter prepared for them, but it is currently blocked because you still need to send the photo.

## PASS: What should I do about the Krankenkasse letter?

- time: 15.4 s (first words after 5.1 s)
- tools: search_files({"query": "Krankenkasse letter"}), read_files({"ids": ["f_5m3wr", "f_mmhu7"], "question": "What should I do about the Krankenk)
- expected: payslip|Gehaltsabrechnung, photo|Passfoto

> The **Krankenkasse Spree** letter (file: *Request for Income Proof*) is asking for two items to verify your health insurance status:
> 
> *   **Action:** Send your latest payslip (Nachweis Ihres aktuellen Arbeitsentgelts) and a passport photo (Passfoto für Ihre Gesundheitskarte).
> *   **Deadline:** You must send these documents by **2026-12-18** via post or the app.
> *   **Consequence:** If not received by the deadline, your insurance status will be reviewed, and your electronic health card (eGK) cannot be issued yet.
> 
> **What to do next:**
> *   A reply letter draft is already prepared for you (blocked on the Today panel). You need to fill in the missing **passport photo** slot and send the letter.
> *   Note: You also need this passport photo for the **EU Blue Card interview** invitation (file: *Invitation to Interview – EU Blue Card*).

## PASS: Why is my net salary lower than my colleague's?

- time: 15.6 s (first words after 9.9 s)
- tools: search_files({"query": "net salary colleague salary comparison"}), read_files({"ids": ["f_mm959", "f_epvc5"], "question": "Why is Priya's net salary lower tha)
- expected: church|Kirchensteuer, 114,44|114.44

> Your net salary is lower than your colleague’s because you are in **Tax Class 1 (Steuerklasse 1)**, which is the highest tax bracket in Germany and applies to the first earner in a household or single individuals. Your pay slip shows that out of your gross salary of **6,000 EUR**, you had the following deductions:
> 
> - Income tax (Lohnsteuer): **-1,271.58 EUR**
> - Church tax (Kirchensteuer): **-114.44 EUR**
> - Health insurance: **-495.00 EUR**
> - Nursing insurance: **-136.50 EUR**
> - Pension insurance: **-558.00 EUR**
> - Unemployment insurance: **-78.00 EUR**
> 
> This results in a net pay of **3,346.48 EUR**.
> 
> In contrast, your colleague is likely in a lower tax class (e.g., Tax Class 3 or 4), which results in lower income tax deductions and thus a higher net salary.
> 
> To change your tax class, you would need to apply for a different one at the **Bürgeramt** (tax office), especially if you are married or have a partner who is also employed.

## CHECK: Was heißt Säumniszuschlag?

- time: 5.4 s (first words after 0.2 s)
- tools: none
- expected: 8,00|8.00|8 €|8 Euro; missing: 8,00|8.00|8 €|8 Euro

> "Säumniszuschlag" bedeutet **Verzögerungszuschlag** oder **Nachzahlungszuschlag**. Es ist eine zusätzliche Gebühr, die von Behörden, Banken oder anderen Institutionen erhoben wird, wenn eine Zahlung, ein Antrag oder eine Frist nicht zum vereinbarten Zeitpunkt erfüllt wurde.
> 
> Der Begriff kommt aus dem Lateinischen:
> *   **Säumnis** = Verzögerung, Verspätung
> *   **Zuschlag** = Zuschlag, zusätzliche Gebühr
> 
> Im Deutschen wird dieser Begriff oft verwendet, um zu beschreiben, dass eine Person oder Organisation eine Zahlung oder eine Frist nicht einhalten hat. In diesem Fall wird eine zusätzliche Gebühr berechnet, um die Verzögerung zu kompensieren.
> 
> Möchten Sie wissen, ob Sie einen Säumniszuschlag haben müssen? Wenn ja, können ich Ihnen helfen, die relevanten Dokumente zu finden.
