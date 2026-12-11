# Demo flow check: patient

Asked through the chat agent on :3005, 11.12.2026 16:08. Test data only.

## PASS: Summarise the discharge letter for Max Mustermann

- time: 5.8 s (first words after 3.3 s)
- tools: search_files({"query": "Max Mustermann discharge letter"}), read_files({"ids": ["f_g6tgf"], "question": "What does this discharge letter say?"})
- expected: Ramipril

> Max Mustermann’s discharge letter from Klinikum Musterstadt (dated 20.11.2026, signed by Dr. med. A. Novak) confirms his hospital stay from 12.11.2026 to 20.11.2026 and lists his diagnoses: right basal pneumonia and newly diagnosed hypertension. He is prescribed Ramipril 5 mg daily, a 10-day course of Amoxicillin ending on 25.11.2026, and Paracetamol as needed. He must see his general practitioner by 27.11.2026 and have a chest X-ray by 01.01.2027, while keeping his blood pressure under 140/90 mmHg.

## PASS: Which medication was changed?

- time: 6.1 s (first words after 4.8 s)
- tools: search_files({"query": "Medikament geändert"}), read_files({"ids": ["f_ukvt2", "f_g6tgf", "f_qvx8t", "f_wr468"], "question": "Welches Medik)
- expected: Ramipril, 5 mg|5mg

> Das Medikament, das geändert wurde, ist Ramipril: Die Entlassbescheinigung vom Klinikum Musterstadt (20.11.2026) listet Ramipril 5 mg als neu (NEU) auf, während das Diktat vom 10.12.2026 von Dr. Krüger bestätigt, dass Namibri 5 mg gut vertragen wird. Es scheint, dass Ramipril von Namibri ersetzt wurde.

## PASS: What does the health insurer need, and by when?

- time: 3.0 s (first words after 1.7 s)
- tools: search_files({"query": "health insurer", "category": "health"})
- expected: 22.12|22 Dec|December 22

> The health insurer (Muster BKK) needs two documents to process your sick pay claim: the follow-up certificate of incapacity from after 21 November 2026 and your discharge letter from Klinikum Musterstadt. You must send them by 22 December 2026, or the insurer cannot continue paying the sick pay. A reply letter is already prepared for you to send the discharge letter.

## PASS: Why was he referred to cardiology?

- time: 2.6 s (first words after 1.6 s)
- tools: search_files({"query": "cardiology referral"})
- expected: kardio|cardio

> He was referred to cardiology because of high blood pressure (arterielle Hypertonie) and palpitations that started after his hospital discharge. Dr. med. S. Krüger issued this referral on December 5, 2026, requesting a long-term EKG and echocardiography within four weeks.

## PASS: What did the GP dictate?

- time: 3.8 s (first words after 2.5 s)
- tools: search_files({"query": "GP doctor"}), read_files({"ids": ["f_ukvt2"], "question": "What did the GP dictate?"})
- expected: Mustermann|Ramipril|Blutdruck|blood pressure

> Dr. Krüger dictated that Max Mustermann’s CRP levels are improving (down to 12 mg/L), Namibri 5 mg is well tolerated, and his blood pressure is 135/85. He requested a long-term EKG with Dr. Weiß and instructed that a follow-up visit be scheduled in four weeks, with an X-ray control not to be forgotten in early January.

## PASS: What have you prepared for me?

- time: 2.0 s (first words after 0.9 s)
- tools: manage_draft({"action": "list"})
- expected: (free answer)

> You have one prepared card: a reply letter to Muster BKK (health insurance) asking for your discharge letter. They asked for it by December 22, 2026, and the draft is ready to send.
> 
> To finish the card, you still need to find and attach your discharge letter from Klinikum Musterstadt.
