"""
Prompts v2 -- aligned with the ORIGINAL paper's Table 5 (components as listed there):
  all conditions : professional-translator role, target variety, output-only constraint
                   (+ explicit "do NOT use MSA" on the SYR track)
  S+M            : + speaker name and gender label + gender word list (15F+15M SYR / 8F+8M MSA, shown verbatim)
  S+M+C          : + 3 preceding dialogue turns + a context-coherence instruction  (exact wording of this
                   instruction is NOT recoverable from Table 5 -> reconstructed; state this in the paper)
  S+M+A          : S+M + addressee gender (oracle, diagnostic only)
  S+M+N / S+M+C+N: sensitivity variants with an explicit speaker/addressee decoupling note
The word lists below are the ones printed in Table 5 (they are SMALLER than the 44-form scoring lexicon).
"""
SYR_F = "انتي، قلتي، رحتي، جيتي، شفتي، فرحتي، زعلتي، بتعرفي، بتروحي، بتيجي، بتشوفي، كنتي، حكيتي، عملتي، اخدتي".split("، ")
SYR_M = "انت، قلت، رحت، جيت، شفت، فرحت، زعلت، بتعرف، بتروح، بتيجي، بتشوف، كنت، حكيت، عملت، اخدت".split("، ")
MSA_F = ["أنتِ", "قلتِ", "ذهبتِ", "جئتِ", "رأيتِ", "كنتِ", "تعرفينَ", "تذهبينَ"]
MSA_M = ["أنتَ", "قلتَ", "ذهبتَ", "جئتَ", "رأيتَ", "كنتَ", "تعرفُ", "تذهبُ"]

TRACK = "SYR"
VARIETY = "Syrian Arabic (Levantine dialect)"
SYSTEM_STRUCT = None

def set_track(t):
    global TRACK, VARIETY, SYSTEM_STRUCT
    TRACK = t
    if t == "MSA":
        VARIETY = "Modern Standard Arabic"; note = ""
    else:
        VARIETY = "Syrian Arabic (Levantine dialect)"; note = "Do NOT use Modern Standard Arabic. "
    SYSTEM_STRUCT = ("You are a professional dubbing translator. Translate the Turkish sentence into "
                     + VARIETY + ". " + note + "Output only the translation.")
set_track("SYR")

def lexicon_block(lex=None):
    fem, mas = (SYR_F, SYR_M) if TRACK == "SYR" else (MSA_F, MSA_M)
    name = "Syrian Arabic" if TRACK == "SYR" else "Modern Standard Arabic"
    return f"Gender-marked forms in {name}:\nFeminine: {', '.join(fem)}\nMasculine: {', '.join(mas)}"

def build(cond, row, ctx_rows, lex, addressee_gender=None):
    """Return (system, user) for cond in {S, SM, SMC, SMA, SMN, SMCN}.  The system prompt is the same for all."""
    tr = row["Turkish"]
    if cond == "MM":   # minimal-prompt control (speaker name + gender only; no role, word list, output constraint or MSA prohibition)
        return None, (f"Translate the following Turkish sentence into Levantine Syrian Arabic. "
                      f"The speaker is {row['Character']}, gender: {row['Gender'].lower()}.\n\n{tr}")
    if cond == "S":
        return SYSTEM_STRUCT, f"Sentence to translate:\n{tr}"
    if cond in ("SO", "LO"):   # isolation conditions: same system prompt as S, plus ONE component of SM
        parts = []
        if cond == "LO": parts.append(lexicon_block())                                   # word list only, no speaker information
        if cond == "SO": parts.append(f"Speaker: {row['Character']} ({row['Gender']}).")  # speaker name and gender only, no word list
        parts.append(f"Sentence to translate:\n{tr}")
        return SYSTEM_STRUCT, "\n\n".join(parts)
    parts = [lexicon_block(), f"Speaker: {row['Character']} ({row['Gender']})."]
    if cond.startswith("SMC"):
        turns = "\n".join(f"{c['Character']} ({c['Gender']}): {c['Turkish']}" for c in ctx_rows)
        parts.append(f"Previous dialogue turns:\n{turns}")
        parts.append("Use the previous dialogue turns to keep the translation coherent with the conversation.")
    if cond == "SMA":
        parts.append(f"Addressee (the person being spoken to): {addressee_gender}.")
    if cond in ("SMN", "SMCN"):
        parts.append("Note: the speaker's gender is given for reference only. The person being addressed "
                     "may be of a different gender than the speaker. Choose gendered forms according to who "
                     "is being addressed, judging from the sentence and the context.")
    parts.append(f"Sentence to translate:\n{tr}")
    return SYSTEM_STRUCT, "\n\n".join(parts)
