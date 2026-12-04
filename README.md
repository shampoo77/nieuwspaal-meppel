# Nieuwspaal Meppel monitor

Controleert Nieuwspaal iedere 12 uur op artikelen waarin Meppel voorkomt en toont de resultaten via GitHub Pages.

## Installeren
1. Maak op GitHub een nieuw **public** repository, bijvoorbeeld `nieuwspaal-meppel`.
2. Upload alle bestanden uit dit pakket, inclusief de map `.github/workflows`.
3. Ga naar **Settings > Pages**. Kies bij **Build and deployment** voor **Deploy from a branch**, branch `main`, map `/ (root)`.
4. Ga naar **Actions**, open `Update Meppel results` en kies **Run workflow** voor de eerste controle.
5. Daarna wordt automatisch iedere 12 uur gecontroleerd.

Je openbare adres wordt normaal: `https://GEBRUIKERSNAAM.github.io/nieuwspaal-meppel/`.

Let op: dit is een onafhankelijk hobbyproject en niet verbonden aan Nieuwspaal.
