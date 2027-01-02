import json, sys, re
src = json.load(open(sys.argv[1]))
SEG = [
 (0.00, 2.38, "Morning, belly's normal."),
 (2.38, 4.22, "Evening, jeans tight?"),
 (4.22, 6.48, "Oh, this is bloating!"),
 (6.48, 9.98, "But not all bloating means excess gas."),
 (9.98, 11.32, "Sometimes constipation,"),
 (11.50, 12.38, "food intolerance,"),
 (12.50, 13.00, "IBS,"),
 (13.00, 15.16, "or a more sensitive gut"),
 (15.16, 17.22, "can also be the reason."),
 (17.22, 20.38, "Because not every swollen belly is a gas problem."),
 (20.38, 21.62, "So notice:"),
 (21.86, 24.46, "do you bloat after a particular food?"),
 (24.92, 27.50, "Or feel relief after passing motion?"),
 (28.22, 30.44, "Occasional bloating is normal."),
 (30.44, 33.52, "But if bloating is persistent,"),
 (33.82, 35.00, "the pain is increasing,"),
 (35.00, 37.58, "or it comes with weight loss,"),
 (37.58, 39.88, "then you need a medical check-up."),
]
out = []
for a, b, txt in SEG:
    ws = txt.split(); wt = [len(re.sub(r'\W', '', x)) + 2.5 for x in ws]
    tot = sum(wt); t = a
    for x, k in zip(ws, wt):
        d = (b - a) * k / tot
        out.append({'text': x, 's': round(t, 3), 'e': round(t + d * 0.92, 3)}); t += d
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=0)
print(len(out), 'words:', ' '.join(w['text'] for w in out))
