# Papierkram: 2-minute video script

**Owner:** Gökhan. **Version:** 11 Dec 2026, after the 15:32 commit (cards on the dashboard, reply-letter card, tested examples guide).

**Slogan (close):** "Papierkram. Your paperwork, understood. Simply yours."
**Contrast line (0:15 only):** "Knows everything. Tells no one."

Every claim below is in `Papierkram/plan/EXAMPLES_SUMMARISE_FIND_ORGANISE.md` §4 ("What's honest to claim") or was tested there.

## Rules for the video

- Aim for 1:50; the hard limit is 2:00.
- Every spoken line is also on screen as a caption (the hall may be loud).
- The first frame is the hook, not a logo.
- The Wi-Fi-off icon stays visible from 0:15 to the end.
- Cut the waiting, never fake an answer. Show one processing card with its timer once.
- On-screen questions must be word for word the ones we tested.
- The cloud chat window in the hook is plain and unnamed. Don't copy a real product's look.
- Model labels are added in the edit: "Qwen 3.5 · on this laptop", "Moonshine · on this laptop".

## Main plan

| Time | Screen | Voice-over |
|---|---|---|
| 0:00 | A German letter is pasted into a plain cloud chat window. Tax ID and salary highlighted. | "Tom moved to Berlin in September. Every week, a German letter. So he does what we all do: pastes it into a cloud chatbot. His tax ID. His salary. Now on a server he will never see." |
| 0:12 | Big text over the cloud chat: *Your letters. Their server.* | *(1.5 s silence)* |
| 0:15 | The Wi-Fi turns off. Big text: *Knows everything. Tells no one.* | "Papierkram reads them right here. Nothing leaves this laptop." |
| 0:20 | Drop the Rundfunkbeitrag reminder and the bank statement. The card "Pay 63,08 € to Beitragsservice" appears with its checks. | "He drops a reminder about the broadcasting fee, and his bank statement. Papierkram reads both: no payment in November. Pay 63 euros by Tuesday." |
| 0:45 | Drop the phone photo of the insurer's letter. The reply-letter card: German letter, English underneath, payslip attached, photo missing. Cut to the appointment card: "4 of 7 documents ready", photo missing. Label: Qwen 3.5. | "His insurer wants documents. Papierkram reads the letter and writes the reply: in German, English underneath, payslip attached. Only one thing is missing: a passport photo. And his Blue Card checklist says the same." |
| 1:10 | Press the mic: "What do I have to do before Christmas?" The answer lists 15, 16 and 18 Dec. Label: Moonshine. | "Then he just asks, out loud." |
| 1:28 | `/system`: everything on 127.0.0.1; the four models and their roles. | "Qwen 3.5 reads every letter and decides what to do. Three smaller models search, extract and listen. Three and a half gigabytes. All on this laptop. No cloud. No API keys." |
| 1:42 | The law firm's court card | "Newcomers today. Tomorrow, the law firms and doctors who are not allowed to upload at all." |
| 1:50 | Black screen, slogan, held for 3 s | "Papierkram. Your paperwork, understood. Simply yours." |

## Fallback (if the dashboard cards fail at recording): chat only

Opening (0:00 to 0:20) and close (1:28 to the end) stay the same.

| Time | Screen | Voice-over |
|---|---|---|
| 0:20 | Chat: "Summarise the letter from the Krankenkasse asking for documents, in English." Label: Qwen 3.5. | "He asks about a German letter, in English. Two seconds later: what the insurer wants, and by when." |
| 0:45 | Chat: "What do I have to do before Christmas?" Label: Moonshine if asked by voice. | "It remembers every letter, every voice memo. Pay the broadcasting fee by the fifteenth. Keys to the landlord the same day. Documents to the insurer by the eighteenth." |
| 1:10 | A file name in an answer is clicked; the real letter opens. | "Every answer opens the file it came from." |

Both chat questions are tested ✅ in the examples guide (§1f, §1g).

## Before recording (17:00, demo laptop)

1. **Lily's drop zone is in `main`.** At 15:32 it was only on `frontend-lily` (14:30). Without it the "he drops" shots can't be filmed: ask Saif to merge it.
2. **Use the expat brain:** `scripts/demo_brain.sh` (one brain per story). Upload the expat files #1 to #8 before; drop the reminder, the bank statement and the insurer photo on camera.
3. **Dismiss the stale card** "Pay 55,08 € to Beitragsservice, due 15.10" before filming (gap 3: it sits next to the 63,08 € card and looks like paying twice).
4. **Numbers on `/system`:** the guide says 3.4 GB for the four models. Check at the freeze; change the voice-over if it differs.
5. **Tunnel off, Wi-Fi off,** Do Not Disturb on, browser full screen.
6. Record each scene as its own clip, so one mistake costs one retake.

## To produce now (no app needed)

1. Hook footage: the plain cloud chat window with Tom's tax ID letter and payslip (10 s)
2. Keynote cards: *Sees everything. Connects nothing.* / *Knows everything. Tells no one.* / the four models with their roles / the slogan
3. Voice-over (who records it: open)
4. iMovie skeleton: voice-over and cards in place, gaps for the app clips
