# Demo flow check: expat

Asked through the chat agent on :3005, 11.12.2026 16:07. Test data only.

## PASS: What have you prepared for me?

- time: 8.8 s (first words after 6.8 s)
- tools: manage_draft({"action": "list"})
- expected: 63,08|63.08, Krankenkasse, 12.01|12 Jan|January 12

> You have three prepared items:
> 
> 1.  **Payment to Beitragsservice:** A payment of 63.08 € is ready to be sent to Beitragsservice by 15.12.2026.
> 2.  **Letter to Krankenkasse Spree:** The letter is blocked because you are missing a passport photo (Passfoto) to send along with your payslip.
> 3.  **Appointment Checklist:** You are ready for an appointment on 12.01.2027 at the Landesamt für Einwanderung Berlin, but you still need to get a biometric passport photo and the last three payslips.

## PASS: What do I have to do before Christmas?

- time: 2.3 s (first words after 1.3 s)
- tools: get_deadlines({"to": "2026-12-24"})
- expected: 63,08|63.08, 15.12|15 Dec|Dec 15|December 15

> You have six tasks before Christmas: pay 63.08 Euro by December 15th, hand over a key and have a heating/water inspection on December 15th and 16th, send documents and make a health insurance request by December 18th.

## PASS: Did I pay the Rundfunkbeitrag?

- time: 7.2 s (first words after 5.7 s)
- tools: search_files({"query": "Rundfunkbeitrag"}), read_files({"ids": ["f_6fram", "f_9a7hp", "f_bvzbk"], "question": "Did I pay the Rundfunkbe)
- expected: no|not, 63,08|63.08

> No, you have not paid the Rundfunkbeitrag. The Beitragsservice sent a reminder on November 10th stating that the payment for September–November (55.08 Euro) was not received, and an 8 Euro late fee has been added, making the total due 63.08 Euro. You must pay this amount by December 15, 2026, or they will issue a formal notice and take enforcement action. A payment draft is already prepared for you.

## PASS: What do I need for my Blue Card appointment, and what's missing?

- time: 6.1 s (first words after 4.0 s)
- tools: search_files({"query": "Blue Card appointment"}), read_files({"ids": ["f_acvcm", "f_9a7hp"], "question": "What documents are needed for the B)
- expected: photo, passport

> For your Blue Card interview on January 12, 2027, you must bring seven original documents: your valid passport, a current biometric photo, your employment contract, your lease agreement or landlord confirmation, your registration certificate, proof of health insurance, and your last three payslips. You have four of these ready, but you are still missing the biometric photo and the last three payslips. The interview is at the Berlin State Office for Migration, room 214, starting at 09:30. You also need to pay the 100 Euro fee.

## PASS: What should I do about the Krankenkasse letter?

- time: 5.1 s (first words after 3.7 s)
- tools: search_files({"query": "Krankenkasse letter"}), read_files({"ids": ["f_jtdks"], "question": "What does this Krankenkasse letter want from m)
- expected: payslip|Gehaltsabrechnung, photo|Passfoto

> The health insurance company Krankenkasse Spree (Versichertennummer: N184402917) is asking for your latest payslip and a passport photo for your health insurance card. You must send these documents by post or via their app no later than December 18, 2026. A reply letter has already been prepared for you, but you still need to find and attach the passport photo.

## CHECK: Why is my net salary lower than my colleague's?

- time: 7.8 s (first words after 4.8 s)
- tools: search_files({"query": "net salary colleague"}), read_files({"ids": ["f_c6wqr", "f_7dui3"], "question": "Why is my net salary lower than my )
- expected: church|Kirchensteuer, 114,44|114.44; missing: 114,44|114.44

> Your net salary is lower because you are in tax class 1 (Steuerklasse 1), which is the highest tax bracket for single people without a spouse, and you are registered as Catholic (rk), which triggers a 9% church tax (Kirchensteuer) on your gross salary. Your payslip shows deductions totaling about 2,653.52 EUR from your 6,000 EUR gross salary, leaving you with 3,346.48 EUR net. Your colleague, Lukas, may be in a different tax class or registered in a different religion, which would result in lower deductions. You should check your registration at the Bürgeramt and possibly register as non-religious (kirchenaustritt) to stop the church tax, which costs about 30 EUR to do at the Amtsgericht.

## PASS: Was heißt Säumniszuschlag?

- time: 3.7 s (first words after 2.0 s)
- tools: search_files({"query": "Säumniszuschlag"})
- expected: 8,00|8.00|8 €|8 Euro

> **Säumniszuschlag** bedeutet „Strafe für verspätete Zahlung". In Ihrem Beitragsservice-Brief vom 10.11.2026 ist ein Säumniszuschlag von 8,00 Euro auf den offenen Betrag von 55,08 Euro addiert worden.
> 
> Sie müssen insgesamt **63,08 Euro** bis spätestens **15.12.2026** überweisen. Es ist bereits eine Zahlungskarte für diese Rechnung vorbereitet.
