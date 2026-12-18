# AI Software Factory

Eksamensprojekt i AI agenter og automatisering, Datamatiker 4. semester, 2026.

## Om projektet

AI Software Factory automatiserer udviklingsprocessen fra en idé i et GitHub Issue til en pull request, der kan gennemgås og godkendes af repositoryets ejer.

Som case anvendes en bilwebapplikation udviklet med Python, Flask, SQLite, HTML, CSS og JavaScript.

## Teknologier

- GitHub – opgavestyring og versionsstyring
- n8n – automatisering og koordinering
- Docker – hosting af n8n
- Python – runner og bilwebapplikation
- Codex CLI – coding agent
- Ollama – lokale sprogmodeller
- Qwen2.5-Coder 7B – Requirements Analyst
- Qwen3.5 9B – AI Review
- WSL 2 – lokalt udviklingsmiljø
- SQLite – database

## Projektstruktur

- bilwebapp/ – bilwebapplikationen og dens tests
- n8n-workflows/ – eksporterede n8n-workflows
- runner/ – håndtering af agent, Git og opgaveudførelse
- scripts/ – scripts til lokal drift af fabrikken

## n8n Workflows

| Workflow | Ansvar |
| --- | --- |
| 01 - Issue Refinement | Omskriver idéer til konkrete specifikationer |
| 02 - Start Task | Sender godkendte opgaver til runneren |
| 03 - Track Pull Requests | Følger pull requests og opgavernes tilstand |
| 04 - Collect Results | Behandler resultater fra runneren |
| 05 - AI Review | Vurderer ændringer ud fra acceptkriterier |
| 06 - Metrics | Beregner statistik over fabrikkens opgaver |

## Forudsætninger

- WSL 2 med Linux
- Docker og n8n
- Python og projektets afhængigheder
- Ollama med de angivne modeller
- Codex CLI med gyldigt login
- Adgang til GitHub-repositoryet

Ved installation i et nyt miljø skal GitHub-credentials, runnerens konfiguration og forbindelserne i n8n opsættes lokalt.

De eksporterede workflows findes i n8n-workflows/ og kan importeres i n8n.

## Opstart

I det konfigurerede lokale miljø anvendes følgende kommando til at starte fabrikken:

    factory-start

Bilwebapplikationen kan startes med:

    factory-web

Fabrikken stoppes med:

    factory-stop

De lokale driftsfunktioner findes i scripts/factory.sh.

## Anvendelse

1. Opret et GitHub Issue med en idé eller ønsket ændring.
2. Fabrikken udarbejder en specifikation.
3. Repositoryets ejer gennemgår og godkender specifikationen.
4. Runneren starter Codex på en separat issue-branch.
5. Agenten implementerer ændringen.
6. Runneren kontrollerer kodeændringer og kører tests.
7. Fabrikken opretter eller opdaterer en pull request.
8. AI Review vurderer ændringerne.
9. Repositoryets ejer godkender og merger ændringerne.

Ved spørgsmål eller fejl afventer fabrikken menneskelig indgriben.

## Implementeringsniveau

### Basic A

- AI-genererede specifikationer
- GitHub-baseret opgavestyring
- Håndtering af opgavetilstande
- Manuel opstart af coding-agent

### Basic B

- Automatisk opstart af coding-agent
- Python Runner med HTTP-interface
- Håndtering af DONE, QUESTION og STUCK
- Automatiseret behandling af pull requests

### Advanced

- Uafhængig kvalitetskontrol
- Verificering af kodeændringer
- Flagging af ændringer i eksisterende tests og .github/
- Review Feedback

### Udvidelser

- AI Review
- Metrics og evaluering af fabrikken

## Sikkerhed og begrænsninger

Repositoryets ejer har det endelige ansvar for godkendelse af specifikationer og merging af pull requests.

Runneren kontrollerer kodeændringer og testresultater uafhængigt af agentens egen rapport.

Safe Agent med fuld Docker-isolering blev forsøgt, men ikke gennemført stabilt. Den endelige coding-agent kører derfor i WSL 2 med Codex' workspace-write-sandbox.

Lokale modeller anvendes til specifikationer og review, mens Codex anvender en cloudbaseret model gennem ChatGPT Plus.

Credentials, adgangstokens og andre hemmeligheder skal konfigureres lokalt og må ikke gemmes i repositoryet.

## Evaluering

Ved Metrics-kørslen den 12. december 2026 var resultaterne:

- 13 opgaver
- 12 mergede opgaver
- 29 udviklingsforsøg
- 6 spørgerunder
- 10 Stuck-hændelser

Resultaterne omfatter også fejl og gentagne forsøg under arbejdet med Docker-isolering.

## Forfatter

Jihad Salim Assi

Datamatiker, 4. semester, 2026.
