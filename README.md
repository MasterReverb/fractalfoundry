# FractalFoundry 2.0 — pakiet wdrożeniowy

Aktualizacja istniejącej aplikacji, nie nowy projekt. Publiczny `index.html` i niezależny `admin.html` są samodzielnymi plikami HTML. Kod CMS i konfiguracja Auth nie występują w publicznym HTML. Wszystkie 40 rekordów modułów produktów zostały zachowane. Dostarczona wersja zawiera kod integracji, ale nie jest opublikowana ani podłączona do kont właściciela.

## Szybki podgląd

Otwórz `public/index.html` w przeglądarce. `public/admin.html` pokaże prawdziwy ekran logowania, ale wymaga skonfigurowania Auth i funkcji Netlify. Nie ma lokalnego obejścia logowania ani zapisu w localStorage. Podglądy produktów są interaktywnymi przykładami, a nie połączonymi kontami produktów. Nie wysyłają poczty i nie tworzą realnych zadań.

## Pliki

- `public/index.html` — publiczna strona, bez CMS.
- `public/admin.html` — oddzielna strona administracyjna, noindex; adres nie jest linkowany z publicznej witryny. Nie jest to tajny adres ani zabezpieczenie samo w sobie.
- `content.json` — treść początkowa, 40 modułów, sekcje, dane firmy, SEO.
- `scripts/render.mjs`, `build.mjs`, `validate.mjs`, `copy.mjs` — generator HTML, migracja palety, walidacja.
- `scripts/style.css`, `client.js`, `admin.css`, `admin.js`, `admin.html`, `logo.png`, `logo-data.mjs` — źródła składane do HTML przy budowaniu.
- `netlify/functions/cms.mjs` — API CMS; `supabase/schema.sql` — baza, RLS, RPC i Storage.
- `netlify.toml`, `.env.example` — konfiguracja; `public/_headers` — generowane nagłówki CSP i noindex.
- `MACIERZ.md`, `RAPORT.md` — zakres funkcji i faktyczne testy.

## Wdrożenie — 5 kroków

### 1. Supabase

1. Utwórz projekt w https://supabase.com/dashboard. Wybierz właściwy region, skonfiguruj zabezpieczenia konta i kopie zapasowe.
2. W SQL Editor uruchom `supabase/schema.sql`. W istniejącym projekcie najpierw wykonaj backup. Skrypt tworzy tabele, role, RLS i dwa publiczne buckety przeznaczone wyłącznie do plików publikowalnych; dodaje też kolumny `type` i `archived` do poprzedniego schematu.
3. W Authentication włącz logowanie e-mail i wyłącz samodzielną rejestrację. Szablon Magic Link/OTP ustaw tak, aby zawierał `{{ .Token }}` (kod jednorazowy). Skonfiguruj SMTP, limity wysyłki i logowania. Szablon zaproszenia powinien zawierać link potwierdzający zaproszenie.
4. Utwórz lub zaproś pierwszego użytkownika, potwierdź jego e-mail, skopiuj rzeczywiste UUID z Auth → Users. W SQL Editor nadaj rolę właściciela:

```sql
insert into public.ff_roles(user_id,role)
values ('TU-WSTAW-RZECZYWISTY-UUID','owner')
on conflict(user_id) do update set role='owner';
```

5. Skopiuj Project URL, publiczny klucz `anon` oraz sekretny klucz `service_role` (implementacja korzysta z kluczy legacy JWT). Nie umieszczaj service_role w HTML, Git ani w publicznych wiadomościach. Zabezpiecz konta właścicieli MFA po stronie usług. Panel używa OTP, nie wdraża dodatkowego drugiego składnika dla własnego logowania.

### 2. Git + Netlify

1. Utwórz prywatne repozytorium i dodaj zawartość głównego katalogu pakietu (nie sam katalog `public`). Nie dodawaj prawdziwego `.env` ani plików klientów.
2. W https://app.netlify.com zaimportuj repozytorium. Ustaw produkcyjną gałąź, np. `main`. Parametry z `netlify.toml`: Node 22, build `npm run build`, publish `public`, functions `netlify/functions`. Netlify instaluje `sharp` do serwerowej obróbki obrazów.
3. W Environment variables ustaw zmienne poniżej, zgodnie z kontekstami. Wymagane sekrety tylko w zaufanym środowisku produkcyjnym; nie udostępniaj ich buildom nieufnych PR/forków.

| Zmienna | Kontekst | Sekret |
|---|---|---|
| `SUPABASE_URL` | Builds, Functions | nie |
| `SUPABASE_ANON_KEY` | Builds, Functions | nie |
| `SUPABASE_SERVICE_ROLE_KEY` | Builds, Functions | TAK |
| `NETLIFY_BUILD_HOOK` | Functions | TAK |
| `NETLIFY_SITE_ID` | Functions | nie |
| `NETLIFY_TOKEN` | Functions | TAK |
| `SITE_URL` | Builds, Functions | nie; docelowa domena HTTPS |
| `FF_REQUIRE_CONTACT` | Builds, Functions | nie; 0 do konfiguracji, 1 przed startem |
| `FF_COMPANY_JSON` | Builds | opcjonalne dane firmy tylko dla pierwszego builda |

4. Pierwsze wdrożenie wykonaj z `FF_REQUIRE_CONTACT=0` w środowisku ograniczonym do osób konfigurujących (np. dostęp chroniony w hostingu, jeśli plan na to pozwala). Nie reklamuj go jako gotowej witryny przed uzupełnieniem danych. Alternatywnie ustaw `FF_COMPANY_JSON` z rzeczywistymi danymi firmy już przed pierwszym buildem: pola `legalName`, `address`, `email`, `phone`, `nip`, `privacy`, `footer`. To dane publikowane, nie tajne. Canonical można ustawić przez `SITE_URL` przy pierwszym buildzie.
5. Po utworzeniu witryny odczytaj Site ID i adres HTTPS. Utwórz Netlify Personal Access Token z możliwie ograniczonymi uprawnieniami i Build Hook dla gałęzi produkcyjnej. Dodaj do zmiennych. Hook ma adres `https://api.netlify.com/build_hooks/...`. Uzupełnij `SITE_URL` i wykonaj ponowny deploy.

### 3. Logowanie do panelu

Wejdź na `https://TWOJA-DOMENA/admin.html` (także dawny `/control-center` przekierowuje do nowego adresu). W Supabase Auth ustaw właściwe Site URL oraz dozwolony redirect `https://TWOJA-DOMENA/admin.html`, potrzebny m.in. dla zaproszeń. Wpisz e-mail konta owner, poproś o kod i wprowadź go z otrzymanej wiadomości. Właściciel może zapraszać nowych administratorów i redaktorów lub nadawać role istniejącym użytkownikom po UUID.

- **Owner:** edycja, publikowanie, pliki, uprawnienia i zaproszenia.
- **Admin:** edycja, publikowanie, pliki; bez zarządzania rolami.
- **Editor:** edycja szkiców i podgląd; bez publikowania, uploadu publicznych plików i zmian ról.

### 4. Uzupełnij treść i opublikuj

W panelu **Firma i SEO** uzupełnij prawdziwą nazwę prawną administratora, adres, e-mail, telefon/NIP jeśli dotyczy, kompletną informację o przetwarzaniu danych i adres canonical. Tekst prywatności powinien odpowiadać rzeczywistemu procesowi oraz usługom; nie jest to gotowa opinia prawna.

Włącz Netlify Forms (form detection) i powiadomienia o nowych zgłoszeniach. Formularz pojawia się po wprowadzeniu nazwy prawnej i informacji o prywatności; w dostarczonym HTML bez tych danych nie jest aktywowany. Ustaw `FF_REQUIRE_CONTACT=1` przed startem publicznym: kolejne publikacje/buildy zostaną zablokowane, gdy brakuje nazwy prawnej, adresu, e-maila, prywatności lub canonical. Nie włączaj tej blokady przed skonfigurowaniem pierwszego szkicu, jeżeli wdrożenie nie ma jeszcze danych.

Kolejność pracy: **Zapisz szkic → Podgląd → Opublikuj → Odśwież status**. Podgląd nie przyjmuje zgłoszeń. API zapisuje szkic w Supabase z kontrolą rewizji, tworzy niezmienny snapshot i wywołuje Build Hook. Build generuje statyczny HTML z konkretnego snapshotu. Potwierdzenie publikacji następuje dopiero po odczytaniu publicznego `ff-version` zgodnego z wersją. Nie zmieniaj ręcznie `public/index.html` w produkcji.

### 5. Sprawdź przed udostępnieniem klientom

- Zaloguj się rzeczywistym OTP. Zmień opis produktu i dodaj moduł; zapisz, wyloguj się, zaloguj ponownie. Zmiana ma być trwała w bazie.
- Opublikuj, poczekaj na `published`, sprawdź na drugim urządzeniu oraz w źródle HTML nowy opis i metatag wersji. Przetestuj przywrócenie historycznej wersji.
- Potwierdź brak uprawnień editor do publish/role/invite/upload/media_edit/media_archive. Sprawdź blokadę dostępu anonimowego do szkiców, wersji i audytu w REST oraz RLS.
- Sprawdź upload obrazu i PDF, pobranie dokumentu, opisy i archiwizację. Publikuj tylko pliki, które mogą być dostępne dla każdego. PDF mają limit 3 MB, podstawowe kontrole formatu i są udostępniane jako pobranie z osobnego bucketu; nie ma pełnego skanera antymalware. Nie przesyłaj dokumentów poufnych ani nieznanego pochodzenia. Archiwizacja nie odwołuje wcześniej publicznych adresów plików. Fizyczne usunięcie ze Storage wymaga sprawdzenia odnośników w opublikowanych wersjach.
- Wyślij prawdziwe zgłoszenie kontaktowe i potwierdź odbiór w Netlify Forms oraz powiadomienie. Sprawdź domenę, HTTPS, CSP, `X-Robots-Tag`, cache-control i canonical.
- Wykonaj Lighthouse na docelowej domenie, testy Safari iOS, Chrome Android, Firefox, Edge, Safari oraz test klawiaturą i czytnikiem ekranu. Nie zastępuj ich testami lokalnymi.

## Obsługa panelu

**Marka i hero** — nagłówki, CTA, kolorystyka w ramach ustalonej palety, animacje, favicon i grafika hero. Oryginalny znak marki jest osadzony na stałe; nie można zastąpić go innym znakiem w CMS. **Produkty i moduły** — dodawanie, edycja, kolejność i usuwanie produktów i modułów, widoczność produktów, galerie i opisy. **Sekcje i FAQ** — treści marketingowe, etykiety menu, kolejność, widoczność, nagłówki, usługi, kroki wdrożenia i FAQ. Produkty i kontakt są obowiązkowymi sekcjami. **Firma i SEO** — dane, prywatność, tytuł, opis, canonical i Open Graph. **Biblioteka** — upload obrazów WebP i PDF, dodawanie do galerii, edycja opisów, archiwizacja. **Historia** — snapshoty publikacji można odtworzyć jako szkic; historia zapisów technicznych znajduje się w `ff_audit` (nie ma odrębnego edytowalnego snapshotu każdej pojedynczej zmiany pola). Stałe etykiety techniczne, formularza i interaktywnych przykładów pozostają w generatorze.

## Aktualizacja wcześniejszego wdrożenia i rollback

Zrób backup Supabase i repozytorium, uruchom zaktualizowany SQL, zamień pliki projektu, wdrożenie uruchom na gałęzi testowej lub oddzielnym środowisku przed produkcją. Generator migruje stare kolory spoza nowej palety przy odczycie zapisanej wersji i dodaje nowe pola copy, nie usuwając portfolio. Jeśli wcześniej stosowano własną paletę, zostanie dopasowana do nowej; znak w nagłówku i stopce zastępuje dostarczony oryginał. Po wdrożeniu zapisz i opublikuj aktualną treść z CMS. Nie wykonuj ręcznych buildów Git, gdy istnieje oczekujący snapshot. W przypadku problemu sprawdź Netlify Deploys i stan wersji w Supabase, nie oznaczaj ręcznie publikacji jako udanej bez zgodności HTML. Rollback Netlify powinien być następnie zsynchronizowany przez odtworzenie i ponowną publikację właściwego snapshotu.

## Testy lokalne

`node scripts/build.mjs`, `npm test`, `node scripts/test-api.mjs`, `python scripts/browser-test.py`, `python scripts/admin-browser-test.py`. Testy browserowe wymagają Playwright i Chromium; ścieżka binarna jest ustawiona w skryptach. Testy API i administracji używają atrap, nie prawdziwych kont. Nie ma testowych haseł ani obejść autoryzacji w produkcyjnym pliku.

Dokumentacja usług: https://supabase.com/docs/guides/auth/auth-email-passwordless ; https://supabase.com/docs/guides/auth/auth-email-templates ; https://docs.netlify.com/build/configure-builds/build-hooks/ ; https://docs.netlify.com/forms/setup/ . Nazwy ekranów paneli dostawców mogą się zmieniać.
