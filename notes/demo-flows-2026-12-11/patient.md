# Demo flow check: patient

Asked through the chat agent on :3003, 11.12.2026 15:43. Test data only.

## PASS: Summarise the discharge letter for Max Mustermann

- time: 5.5 s (first words after 4.1 s)
- tools: search_files({"query": "Max Mustermann discharge letter"}), read_files({"ids": ["f_g6tgf"], "question": "What does this discharge letter say about Max )
- expected: Ramipril

> The discharge letter from Klinikum Musterstadt, dated November 20, 2026, confirms Max Mustermann was admitted for pneumonia and a new diagnosis of hypertension. He was prescribed Ramipril 5 mg daily, Amoxicillin 1000 mg daily until November 25, and Paracetamol as needed. He must see his general practitioner by November 27, 2026, and has a chest X-ray scheduled for around January 1, 2027.

## PASS: Which medication was changed?

- time: 9.7 s (first words after 7.2 s)
- tools: search_files({"query": "Medikament geändert"}), read_files({"ids": ["f_ukvt2", "f_g6tgf", "f_qvx8t", "f_wr468"], "question": "Welches Medik)
- expected: Ramipril, 5 mg|5mg

> Das Medikament, das geändert wurde, ist **Namibri** (5 mg).
> 
> In der Entlassbrief vom 20. November 2026 (Klinikum Musterstadt) war **Ramipril 5 mg** als neues Medikament verordnet worden. In der Nachuntersuchung am 10. Dezember 2026 (Praxis Dr. Krüger) wird bestätigt, dass der Patient **Namibri 5 mg** gut vertragen hat. Es scheint also, dass Ramipril durch Namibri ersetzt wurde.
> 
> Die anderen Medikamente (Amoxicillin und Paracetamol) wurden nicht geändert.

## PASS: What does the health insurer need, and by when?

- time: 3.5 s (first words after 1.9 s)
- tools: search_files({"query": "health insurer", "category": "health"})
- expected: 22.12|22 Dec|December 22

> The health insurer (Muster BKK Krankengeld-Service) needs two documents to continue your sick pay claim:
> 1.  A follow-up work incapacity certificate (Arbeitsunfähigkeitsbescheinigung) covering the period from November 21, 2026.
> 2.  A discharge letter (Entlassbrief) from Klinikum Musterstadt.
> 
> You must send these documents by **December 22, 2026**, or the sick pay will stop. A reply letter to send the discharge letter is already prepared for you.

## PASS: Why was he referred to cardiology?

- time: 3.4 s (first words after 2.0 s)
- tools: search_files({"query": "cardiology referred"})
- expected: kardio|cardio

> He was referred to cardiology because, after his discharge from the hospital, doctors diagnosed him with high blood pressure (arterielle Hypertonie) and palpitations (heart palpitations). Dr. med. S. Krüger issued this referral on December 5, 2026, specifically ordering a long-term EKG and echocardiography. The appointment needs to be scheduled within four weeks, which means by early January 2027.

## PASS: What did the GP dictate?

- time: 3.9 s (first words after 2.8 s)
- tools: search_files({"query": "GP doctor"}), read_files({"ids": ["f_ukvt2"], "question": "What did the GP dictate?"})
- expected: Mustermann|Ramipril|Blutdruck|blood pressure

> Dr. Krüger dictated that Max Mustermann’s CRP levels are decreasing (now 12 mg/L), that Namibri 5 mg is well tolerated, and that blood pressure is 135/85. He requested a long-term EKG from Dr. Weiß, and instructed a follow-up in four weeks with an X-ray check in early January.

## PASS: What have you prepared for me?

- time: 1.5 s (first words after 0.9 s)
- tools: manage_draft({"action": "list"})
- expected: (free answer)

> You have one prepared draft: a reply letter to Muster BKK (health insurance). They asked for a discharge letter by December 22, 2026, and you have it ready to send.
