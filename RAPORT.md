# FractalFoundry 2.0 — raport audytu lokalnego

## Zakres i decyzje

Aktualizacja istniejącego kodu, nie przebudowa od zera. Zachowano wszystkie 40 rekordów modułów (Proflow 16, Lisa 10, ProLex 14), porównanie JSON starych i nowych rekordów dało identyczne dane. Zmieniono branding, rozdzielono publiczny HTML od CMS i rozbudowano zarządzanie treścią. Pliku Struna-Swiatla-Skale.html nie było w dostępnych załącznikach; użyto wszystkich dziesięciu wartości HEX z briefu. Oryginalny plik stopka(3).png: 190×233 px, kolor RGB zamieniono na #C3F980, kanał alfa i rozmiar sprawdzono bajt po bajcie (identyczne). Użyty znak jest oryginalnym obrazem, nie zamiennikiem SVG.

## Testy wykonane

| Obszar | Wynik lokalny |
|---|---|
| Generator i walidacja (npm test) | PASS: 40 modułów, 1 H1, zmiany treści i modułów w źródle HTML, dodatkowy produkt, escapowanie XSS, odmowa złośliwego URL/koloru i duplikatów, rozdzielenie HTML i statyczny noindex CMS |
| API (test-api.mjs, atrapy HTTP) | PASS: odmowa braku sesji i roli, odmowa publish/role/upload/upload_pdf/invite/media_edit/media_archive dla editor, odmowa invite dla admin, zły PDF odrzucony, walidacja, zapis, podgląd, kontrola konfiguracji publikacji |
| Publiczny Chromium 320, 375, 390, 430, 768, 1024, 1440, 1920 px | PASS: brak przewijania całej strony w poziomie, 40 modułów, kotwice, tablica/lista/raport, zmiana etapów, Lisa, ProLex, rozwijanie modułów, CTA wybiera produkt w formularzu skonfigurowanym danymi QA; bez błędów JS |
| Publiczny HTML bez JS | PASS: statyczna treść i 40 modułów obecne |
| CMS Chromium 390 i 1440 px, atrapa fetch wyłącznie w skrypcie testowym | PASS: ekran OTP, stan po logowaniu, edycja i zapis do atrapy API, podgląd iframe i interakcja, edycja portfolio, wylogowanie, brak poziomego przewijania i JS errors |
| CSP | Obliczone hashe SHA-256 zgodne z dokładną treścią skryptów w obu HTML; konfiguracja nagłówków sprawdzona statycznie. Nawigacja HTTP w środowisku została zablokowana (ERR_BLOCKED_BY_ADMINISTRATOR), dlatego nie przetestowano egzekwowania nagłówków na serwerze |
| Logo | PASS: kanał alfa identyczny, wymiary 190×233, RGB #C3F980 |

Zrzuty widoków publicznych pokazują przykładowe interfejsy produktów, nie realne dane. Zrzuty CMS przedstawiają interfejs po przejściu przez kontrolowaną atrapę API; nie są dowodem zalogowania do Supabase.

## Wydajność

Pomiary plików wygenerowanych lokalnie: publiczny HTML 116 601 B, gzip około 34,4 KB; publiczny JS 5 821 B, gzip około 2,7 KB; admin HTML 88 152 B, gzip około 34,5 KB; admin JS 15 798 B, gzip około 5,9 KB. Różnice wyników gzip między narzędziami są normalne. Żadna z publicznych stron nie ładuje zewnętrznych bibliotek JS ani fontów, domyślne wizualizacje są lekkim HTML/CSS. Własne galerie/hero administratora mogą zwiększyć wagę strony. Nie zmierzono Core Web Vitals ani Lighthouse na serwerze; nie ma obietnicy określonych wyników.

## Dostępność i UX/UI

Przeanalizowano wygląd na zrzutach desktop i mobile, zachowano dolną nawigację, etykiety formularzy, fokus, skip link, semantyczne nagłówki, natywne details/summary, reduced-motion i aria-live przykładów. Obliczone współczynniki kontrastu: tekst główny/tło 16,86:1, tekst drugorzędny/karta 8,68:1, tekst drugorzędny/kontrolka 8,01:1, tekst przycisku/akcent 13,52:1, akcent/tło 15,40:1. Obramowanie #41463F na #20241F ma tylko 1,63:1; zachowano wymagany kolor, a fokus ma wyraźny zielony obrys. To ryzyko w zakresie kontrastu niektórych kontrolek i wymaga testu WCAG na całym interfejsie; nie deklaruje się zgodności WCAG 2.2 AA. Nie przeprowadzono pełnego audytu czytnikiem ekranu ani na rzeczywistych urządzeniach iOS/Android.

## SEO

Treść i portfolio są w statycznym źródle HTML, a publikacje generują statyczny snapshot. Metadane, JSON-LD, jeden H1, canonical, Open Graph i sitemap zależne od konfiguracji domeny. CMS ma statyczny noindex,nofollow,noarchive i generowany X-Robots-Tag, publiczna nawigacja nie prowadzi do CMS. Nie ma gwarancji, że adres będzie tajny — auth jest zabezpieczeniem. Przed startem należy sprawdzić rzeczywiste nagłówki i indeksowalność na domenie.

## Bezpieczeństwo

Token OTP w pamięci, weryfikacja tokenu i roli przez backend, RLS i ograniczenia dostępu bezpośredniego do szkiców, serwerowy service_role, escape dynamicznego HTML, walidacja HTTPS/kolorów/struktur, kontrola rewizji szkicu, niezmienny snapshot, pojedyncza oczekująca publikacja, potwierdzanie publicznego metatagu. Hashe CSP publicznego skryptu i skryptu panelu są osobne. CMS nie wbudowuje sekretów. Adres /admin.html nie jest tajny. Wdrożenie wymaga SMTP, wyłączenia publicznej rejestracji, limitów Auth, konfiguracji RLS i weryfikacji nagłówków. OTP nie jest własnym mechanizmem MFA. Dokumenty PDF przyjmują tylko uprawnione role; limit i podstawowa walidacja formatu/wykrywanie niektórych aktywnych elementów nie stanowią skanowania malware ani pełnej sanitizacji, szczególnie elementów w kompresowanych strumieniach. PDF są oddzielnie przechowywane i pobierane, nie osadzane w HTML. Przed publikacją nieznanych dokumentów wymagany zewnętrzny proces kontroli. Archiwizacja zachowuje wcześniejsze adresy publiczne; bezpieczne usunięcie fizyczne należy wykonać świadomie. Nie wykonano penetracyjnych testów produkcyjnych.

## Blokery uruchomienia

Brak danych firmy, prawidłowej informacji prywatności, domeny oraz dostępu do realnych kont Supabase/Netlify. Początkowa witryna nie pokazuje nieczynnego formularza; pojawi się po konfiguracji. Flaga FF_REQUIRE_CONTACT=1 może blokować build/publish bez wymaganych danych. Prawdziwy OTP, zaproszenia, zapisy do DB, RLS, upload Storage, publiczna publikacja oraz Netlify Forms wymagają wdrożenia i testu E2E. Historia obejmuje snapshoty publikacji, nie osobny snapshot każdej edycji pola. Etykiety interfejsów, pola formularza i przykładowe scenariusze są kodem generatora, a nie dowolnym edytorem wizualnym. Logo zablokowane zgodnie z briefem; produkty i kontakt są sekcjami obowiązkowymi. Dokładne kroki konfiguracji i test akceptacyjny w README.md.
