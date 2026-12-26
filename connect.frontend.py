from pathlib import Path
def edit(file, old, new, count=1):
    p = Path(file); s = p.read_text(encoding="utf-8")
    if old not in s: raise SystemExit(f"Not found in {file}: {old[:60]!r}")
    p.write_text(s.replace(old, new, count), encoding="utf-8")
A = "src/services/api.ts"
edit(A, "const timeoutId = setTimeout(() => controller.abort(), 8000);",
        "const timeoutId = setTimeout(() => controller.abort(), 90000);\n  const token = localStorage.getItem('ms_token');")
edit(A, "'Content-Type': 'application/json',\n", "'Content-Type': 'application/json',\n        ...(token ? { Authorization: `Bearer ${token}` } : {}),\n")
edit(A, "return (await res.json()) as T;", "const body = await res.json();\n    if (body?.token) localStorage.setItem('ms_token', body.token);\n    return body as T;")
edit(A, "return requestFastApi<AppDataState>('/dashboard');",
        "const server = await requestFastApi<AppDataState>('/dashboard');\n    return { ...server, centres: structuredClone(INITIAL_DEMO_DATA.centres) };")
for start, call in [
    ("async toggleActivity(id: string): Promise<DailyActivity[]> {", "`/activities/${id}`, { method: 'PATCH' }"),
    ("async deleteActivity(id: string): Promise<DailyActivity[]> {", "`/activities/${id}`, { method: 'DELETE' }"),
    ("async deleteJournalEntry(id: string): Promise<JournalEntry[]> {", "`/journal/${id}`, { method: 'DELETE' }"),
    ("async deleteConversation(id: string): Promise<ChatConversation[]> {", "`/chat/conversations/${id}`, { method: 'DELETE' }")]:
    ret = start.split("Promise<")[1].split(">")[0]
    edit(A, start, start + f"\n    if (!isDemoModeEnabled()) return requestFastApi<{ret}>({call});")
edit("src/App.tsx", "setData((prev) => ({ ...prev, profile }));\n    navigate", "setData((prev) => ({ ...prev, profile }));\n    loadWorkspace();\n    navigate")
edit(A, "988 (call or text)", "Tele-MANAS on 14416")
H = "src/pages/HelpPage.tsx"
for old, new in [("988 Suicide &amp; Crisis Lifeline", "Tele-MANAS (India)"),
    ("Call or text <strong>988</strong> anytime (US &amp; Canada).", "Call <strong>14416</strong> anytime."),
    ('href="tel:988"', 'href="tel:14416"'), ("Call 988", "Call 14416"),
    ("Crisis Text Line</h2>", "Emergency</h2>"),
    ("Prefer typing? Text <strong>HOME to 741741</strong> to connect with a trained volunteer responder.", "In immediate danger, call <strong>112</strong>."),
    ('href="sms:741741"', 'href="tel:112"'), ("Text 741741", "Call 112")]:
    edit(H, old, new)
edit("src/pages/ConsentPage.tsx", "call 988 or local emergency", "call Tele-MANAS (14416) or local emergency")
edit("src/pages/DashboardPage.tsx", "Access 988 Lifeline, Crisis Text Line,", "Access Tele-MANAS, emergency numbers,")
edit("package.json", '"esbuild": "^0.25.0"', '"esbuild": "^0.28.0"')
p = Path("src/pages/AnalyticsPage.tsx")
p.write_text(p.read_text(encoding="utf-8").replace("/ series.length", "/ (series.length || 1)"), encoding="utf-8")
print("Frontend connected.")