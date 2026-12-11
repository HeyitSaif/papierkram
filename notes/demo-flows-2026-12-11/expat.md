# Demo flow check: expat

Asked through the chat agent on :3003, 11.12.2026 15:41. Test data only.

## PASS: What have you prepared for me?

- time: 7.9 s (first words after 6.1 s)
- tools: manage_draft({"action": "list"})
- expected: 63,08|63.08, Krankenkasse, 12.01|12 Jan|January 12

> You have three prepared items:
> 
> 1.  **Ready to pay:** A broadcasting fee of 63.08 € is due on December 15th to Beitragsservice.
> 2.  **Blocked letter:** You need to send a passport photo to the Krankenkasse Spree by December 18th; this is currently missing.
> 3.  **Ready checklist:** You have four of seven documents prepared for your immigration appointment on January 12th, 2027, but you still need to get a passport photo and the last three pay slips.

## PASS: What do I have to do before Christmas?

- time: 2.8 s (first words after 1.2 s)
- tools: get_deadlines({"to": "2026-12-24"})
- expected: 63,08|63.08, 15.12|15 Dec|Dec 15|December 15

> Before Christmas, you have six tasks to complete:
> 
> *   **By December 15th:** Pay a Broadcasting Fee of 63.08 EUR and provide a key to the building management.
> *   **By December 16th:** Arrange for a heating repair and water pipe inspection, and schedule a visit from a plumber.
> *   **By December 18th:** Send income proof and a passport photo, and submit a request to your health insurance.

## PASS: Did I pay the Rundfunkbeitrag?

- time: 6.9 s (first words after 4.9 s)
- tools: search_files({"query": "Rundfunkbeitrag"}), read_files({"ids": ["f_mcfi9", "f_zte4w"], "question": "Did I pay the Rundfunkbeitrag?"})
- expected: no|not, 63,08|63.08

> No, you have not paid the Rundfunkbeitrag. The Beitragsservice sent a reminder on November 10th stating that the payment for September through November 2026 (55.08 Euro) has not been received. Because it is late, an 8 Euro surcharge was added, bringing the total due to 63.08 Euro. You must pay this amount by December 15th, 2026, or they will issue a formal demand notice and potentially take legal action. A draft payment card is already prepared for you on the Today panel.

## PASS: What do I need for my Blue Card appointment, and what's missing?

- time: 7.9 s (first words after 5.2 s)
- tools: search_files({"query": "Blue Card appointment"}), read_files({"ids": ["f_tqi43", "f_5m3wr"], "question": "What documents does the Blue Card i)
- expected: photo, passport

> For your Blue Card interview on January 12, 2027, the Berlin State Office for Migration requires seven original documents: a valid passport, a current biometric photo, your employment contract, your rental contract or landlord confirmation, your registration confirmation, proof of health insurance, and your last three payslips.
> 
> You currently have four of these ready. You still need to get: a current biometric photo and your last three payslips.
> 
> Also, your health insurer (Krankenkasse Spree) is asking for your latest payslip and a passport photo by December 18, 2026. You are missing the passport photo for this request as well.

## PASS: What should I do about the Krankenkasse letter?

- time: 5.9 s (first words after 4.1 s)
- tools: search_files({"query": "Krankenkasse letter"}), read_files({"ids": ["f_5m3wr"], "question": "What should I do about the Krankenkasse letter)
- expected: payslip|Gehaltsabrechnung, photo|Passfoto

> The health insurance (Krankenkasse Spree) is asking for your latest payslip and a passport photo to verify your insurance status. You must send these by December 18, 2026, either by post or through their app. A draft reply letter is already prepared for you, but it is still missing the passport photo. Also, your EU Blue Card interview invitation requires the same passport photo, so it’s important to get it ready.

## PASS: Why is my net salary lower than my colleague's?

- time: 8.3 s (first words after 5.7 s)
- tools: search_files({"query": "net salary colleague salary comparison"}), read_files({"ids": ["f_mm959", "f_epvc5"], "question": "Why is Priya Nair's net salary lowe)
- expected: church|Kirchensteuer, 114,44|114.44

> Your net salary is lower because your gross monthly salary of 6,000 EUR is reduced by several mandatory deductions before payment. According to your November 2026 pay slip from Nordlicht Software GmbH, the deductions include:
> 
> *   Income tax (Lohnsteuer): -1,271.58 EUR
> *   Church tax (Kirchensteuer): -114.44 EUR
> *   Health insurance (Krankenversicherung): -495.00 EUR
> *   Nursing insurance (Pflegeversicherung): -136.50 EUR
> *   Pension insurance (Rentenversicherung): -558.00 EUR
> *   Unemployment insurance (Arbeitslosenversicherung): -78.00 EUR
> 
> This leaves you with a net take-home pay of 3,346.48 EUR, which was deposited into your Spreebank account on November 30, 2026.

## PASS: Was heißt Säumniszuschlag?

- time: 14.9 s (first words after 2.4 s)
- tools: search_files({"query": "Säumniszuschlag"})
- expected: 8,00|8.00|8 €|8 Euro

> **Säumniszuschlag** bedeutet „Verzugszuschlag“ oder „Fristverzugsurkunde“ – es ist eine zusätzliche Gebühr, die hinzugefügt wird, wenn eine Zahlung nicht fristgerecht erfolgt.
> 
> In Ihrem Fall hat der **Beitragsservice** (Sendungsbetrag) einen Säumniszuschlag von **8,00 Euro** auf Ihren offenen Betrag von 55,08 Euro aufgeschlagen. Das macht einen Gesamtbetrag von **63,08 Euro**.
> 
> Sie müssen diesen Betrag bis spätestens **15.12.2026** überweisen.
> 
> **Zu tun:**
> - Überweisen Sie **63,08 Euro** an den Beitragsservice (IBAN: DE72 0909 0027 0049 2718 30)
> - Verwendungszweck: **492718305**
> - Frist: **15.12.2026**
> 
> Wenn die Zahlung nicht fristgerecht einläuft, wird ein Festsetzungsbescheid erstellt und der Betrag kann durch Zwangsvollstreckung eingezogen werden.
