# VoteDin — Django Beginner Guide (Banglish)

Ei guide ta specially banano hoyeche jeno tumi Django age kokhonoi practice na korleo puro VoteDin project er structure, code, ar viva/presentation e Sir ke confident vabe explain korte paro.

---

## 1. Django MVT Architecture (Sojoj Bhashay)
- **Model (`models.py`):** Database er table define kore. SQL likhte hoy na; Python class likhle Django ORM table baniye dey.
  - *Beginner Mistake:* `models.py` change korar por `makemigrations` ar `migrate` na chalale `OperationalError: no such column` ashe!
- **View (`views.py`):** Brain of the app. Request asle check kore user logged-in kina, permission ache kina, database theke data ane, ar template e pathay.
  - *Beginner Mistake:* `POST` form save korar por `render()` dile browser refresh (F5) korle form 2 bar submit hoy! Tai `POST` er por sobsomoy `return redirect(...)` dite hoy.
- **Template (`templates/*.html`):** User ja dekhe (HTML + Bootstrap 5). `{{ variable }}` diye data dekhay ar `{% if ... %}` diye logic likhe.
  - *Beginner Mistake:* `<form method="post">` er bhetore `{% csrf_token %}` na dile `403 Forbidden (CSRF verification failed)` ashe!

---

## 2. VoteDin er 5 ta Core Security & Logic Concept (Sir ke Je Bhabe Bolbe)

1. **5-Tier Role Security (`accounts/permissions.py`):**
   - HTML e button hide korai security na. Keu URL likhe direct dhukte pare. Tai prottek sensitive view er upore `@super_admin_required`, `@admin_required`, ba `@voter_required` decorator bosano hoyeche.
2. **Secret Ballot Separation (`voting/models.py` & `voting/services.py`):**
   - Vote duto alada table e save hoy:
     - `BallotParticipation`: Sudhu record rakhe **ke** vote diyeche + ekta receipt code (`VD-...`), kono candidate ID nei.
     - `AnonymousVote` + `AnonymousVoteSelection`: Sudhu **kon candidate** vote peyeche seta save kore, kono voter ID nei!
   - `with transaction.atomic():` + `UniqueConstraint(election, voter)` use koray ekjon voter 2 bar click korleo double vote hobe na.
3. **Dynamic Eligibility Engine (`eligibility/services.py`):**
   - Frontend (browser) er kono eligibility info trust kora hoy na. Vote submit korar thik ag muhurte backend abar `EligibilityService.evaluate(election, user)` run kore check kore.
4. **Live Countdown & Polling (`static/js/votedin.js` & `/live/summary/`):**
   - `data-countdown-to` attribute diye prottek election e real-time countdown chole.
   - Prottek 30 second e `/live/summary/` theke dashboard count update hoy, kintu idle session timeout extend hoy na.
5. **Standalone Windows `.exe` (`VoteDin.spec` & `desktop_launcher.py`):**
   - PyInstaller diye Django + Waitress + PyWebView bundle kora hoyeche (`dist\VoteDin\VoteDin.exe`). Notun PC te click korlei automatic `.env`, `db.sqlite3`, ar `superadmin` toiri hoye app open hoy!
