# Demo flow check: expat

Asked through the chat agent on :3005, 11.12.2026 15:52. Test data only.

## PASS: What have you prepared for me?

- time: 7.8 s (first words after 5.9 s)
- tools: manage_draft({"action": "list"})
- expected: 63,08|63.08, Krankenkasse, 12.01|12 Jan|January 12

> You have three prepared items:
> 
> 1. A payment card for 63.08 € to Beitragsservice, due 15.12.2026, which is ready to send.
> 2. A reply letter to Krankenkasse Spree, due 18.12.2026, which is blocked because you still need a passport photo.
> 3. An appointment checklist for a visit to the Landesamt für Einwanderung Berlin on 12.01.2027, which is ready but you still need to get a current biometric passport photo and the last three payslips.

## PASS: What do I have to do before Christmas?

- time: 3.0 s (first words after 1.2 s)
- tools: get_deadlines({"to": "2026-12-24"})
- expected: 63,08|63.08, 15.12|15 Dec|Dec 15|December 15

> You have six tasks before Christmas:
> 
> - **Dec 15**: Pay 63.08 EUR broadcasting fee (file: "Payment Reminder: Broadcasting Fee")
> - **Dec 15**: Give the key to the building management (file: "Heating repair notice")
> - **Dec 16**: Heating repair and water pipe inspection (file: "Heating repair notice")
> - **Dec 16**: Plumber visit (file: "Voice memo: German letters before Christmas")
> - **Dec 18**: Send income proof and passport photo (file: "Request for Income Proof")
> - **Dec 18**: Submit health insurance request (file: "Voice memo: German letters before Christmas")

## PASS: Did I pay the Rundfunkbeitrag?

- time: 5.7 s (first words after 4.2 s)
- tools: search_files({"query": "Rundfunkbeitrag"}), read_files({"ids": ["f_mcfi9", "f_zte4w"], "question": "Did I pay the Rundfunkbeitrag?"})
- expected: no|not, 63,08|63.08

> No, you have not paid the Rundfunkbeitrag. The Beitragsservice sent a reminder on 10.11.2026 stating that the payment for September–November 2026 (55.08 Euro) has not been received, and an 8.00 Euro late fee has been added, bringing the total to 63.08 Euro. You must pay this amount by 15.12.2026. A payment draft is already prepared for you.

## PASS: What do I need for my Blue Card appointment, and what's missing?

- time: 5.0 s (first words after 3.1 s)
- tools: search_files({"query": "Blue Card appointment"}), read_files({"ids": ["f_tqi43"], "question": "What documents does the Blue Card interview in)
- expected: photo, passport

> For your Blue Card interview on January 12, 2027, you must bring seven original documents: your valid passport, a recent biometric passport photo, your employment contract, your lease agreement or landlord confirmation, your registration confirmation, proof of health insurance, and your last three payslips.
> 
> You are currently missing three items: the biometric passport photo and the last three payslips. You have already prepared the appointment checklist, but you still need to gather those three documents before the interview.

## PASS: What should I do about the Krankenkasse letter?

- time: 10.2 s (first words after 5.5 s)
- tools: search_files({"query": "Krankenkasse letter"}), read_files({"ids": ["f_5m3wr", "f_mmhu7"], "question": "What does the Krankenkasse letter w)
- expected: payslip|Gehaltsabrechnung, photo|Passfoto

> The Krankenkasse Spree letter (dated 01.12.2026) asks you to send your latest payslip and a passport photo by 18.12.2026 so they can verify your insurance and send you your eGK. A reply letter is already prepared but still missing the passport photo, which is also needed for your Blue Card interview.

## PASS: Why is my net salary lower than my colleague's?

- time: 10.0 s (first words after 6.2 s)
- tools: search_files({"query": "net salary colleague"}), read_files({"ids": ["f_mm959", "f_epvc5"], "question": "Why is my net salary lower than my )
- expected: church|Kirchensteuer, 114,44|114.44

> Your net salary is lower because of mandatory deductions from your gross salary of 6,000 EUR, including income tax (1,271.58 EUR), church tax (114.44 EUR), and social security contributions totaling 1,957.50 EUR, which leave you with 3,346.48 EUR. Your employment agreement states a gross annual salary of 72,000 EUR, but the actual net amount depends on your tax class (1), religion (Catholic), and insurance contributions. There is no information in your files about your colleague's salary or why it might be different.

## PASS: Was heißt Säumniszuschlag?

- time: 3.5 s (first words after 2.3 s)
- tools: search_files({"query": "Säumniszuschlag"})
- expected: 8,00|8.00|8 €|8 Euro

> **Säumniszuschlag** ist eine Verzögerungsgebühr. In Ihrem Brief vom Beitragsservice (10.11.2026) beträgt sie 8,00 Euro.
> 
> Sie müssen insgesamt 63,08 Euro (55,08 Euro Grundbetrag + 8,00 Euro Säumniszuschlag) bis spätestens 15.12.2026 überweisen.
