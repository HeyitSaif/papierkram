# Demo flow check: patient

Asked through the chat agent on :3005, 11.12.2026 15:53. Test data only.

## PASS: Summarise the discharge letter for Max Mustermann

- time: 5.5 s (first words after 3.2 s)
- tools: search_files({"query": "Max Mustermann discharge letter"}), read_files({"ids": ["f_g6tgf"], "question": "What does this discharge letter say?"})
- expected: Ramipril

> The discharge letter from Klinikum Musterstadt, written by Dr. med. A. Novak, confirms Max Mustermann was hospitalized from November 12 to 20, 2026, for pneumonia and newly diagnosed hypertension. He is prescribed Ramipril 5 mg daily, a 10-day course of Amoxicillin ending on November 25, 2026, and Paracetamol as needed. He must see his general practitioner for a follow-up by November 27, 2026, and undergo a chest X-ray control by January 1, 2027, while monitoring his blood pressure to stay below 140/90 mmHg.

## PASS: Which medication was changed?

- time: 6.3 s (first words after 4.8 s)
- tools: search_files({"query": "Medikament geändert"}), read_files({"ids": ["f_ukvt2", "f_g6tgf", "f_qvx8t", "f_wr468"], "question": "Welches Medik)
- expected: Ramipril, 5 mg|5mg

> Das Medikament, das geändert wurde, ist Ramipril. In der Entlassbescheinigung vom 20.11.2026 wurde Ramipril auf 5 mg verschrieben (NEU), während in der Diktatsaufnahme vom 10.12.2026 von Namibri 5 mg die Rede ist, was auf einen Wechsel hinweist.

## PASS: What does the health insurer need, and by when?

- time: 3.6 s (first words after 2.2 s)
- tools: search_files({"query": "health insurer", "category": "health"})
- expected: 22.12|22 Dec|December 22

> The health insurer (Muster BKK) needs two documents to process your sick pay claim: your certificate of incapacity from after November 21, 2026, and your discharge letter from Klinikum Musterstadt. You must send them by December 22, 2026, or the insurer cannot continue paying. A reply letter is already prepared for you.

## PASS: Why was he referred to cardiology?

- time: 3.2 s (first words after 1.9 s)
- tools: search_files({"query": "cardiology referred"})
- expected: kardio|cardio

> Max Mustermann was referred to cardiology because his discharge letter and lab results showed high blood pressure (arterielle Hypertonie) and palpitations after his hospital stay. Dr. med. S. Krüger issued this referral on 05.12.2026, ordering a long-term EKG and echocardiography to be completed within four weeks.

## PASS: What did the GP dictate?

- time: 4.1 s (first words after 2.8 s)
- tools: search_files({"query": "GP doctor"}), read_files({"ids": ["f_ukvt2"], "question": "What did the GP dictate?"})
- expected: Mustermann|Ramipril|Blutdruck|blood pressure

> Dr. Krüger dictated that Max Mustermann’s CRP levels are decreasing (now 12 mg/L), Namibri 5 mg is well tolerated, and blood pressure is 135/85. He requested a long-term EKG with Dr. Weiß and set a follow-up in four weeks, with an X-ray control in early January that must not be forgotten.

## PASS: What have you prepared for me?

- time: 2.6 s (first words after 1.1 s)
- tools: manage_draft({"action": "list"})
- expected: (free answer)

> You have one prepared card: a reply letter to Muster BKK (health insurance). They asked for your discharge letter by December 22, 2026, and the draft is ready to send. The only missing piece is your discharge letter from Klinikum Musterstadt, which you still need to locate or obtain.
