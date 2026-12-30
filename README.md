# Cote des cartes Pokémon

Base de données des cartes Pokémon : collections classées par valeur, meilleures cartes, historique des prix, rentabilité des boosters, extensions à venir et classeur personnel.

## Mise en ligne

1. Créez un dépôt GitHub **public** dont la branche principale s'appelle `main`. (GitHub Pages sur un dépôt privé demande un abonnement payant.)
2. Dans **Settings > Pages**, choisissez **Source : GitHub Actions**.
3. Envoyez tout le contenu de ce dossier dans le dépôt, y compris le dossier caché `.github` :

   ```
   git init -b main
   git add .
   git commit -m "Première version"
   git remote add origin https://github.com/VOTRE-COMPTE/VOTRE-DEPOT.git
   git push -u origin main
   ```

4. Dans l'onglet **Actions**, attendez la fin de « Mettre à jour et publier le site ». L'adresse est alors `https://VOTRE-COMPTE.github.io/VOTRE-DEPOT/`.

Si la première exécution a échoué parce que l'étape 2 n'était pas faite, relancez-la avec **Run workflow**.

## Fonctionnement

- Chaque jour, `scripts/build.py` télécharge les cotes et reconstruit le site. Si une source est indisponible, la version précédente reste en ligne.
- Une fois par semaine, un relevé est ajouté à `history/`. C'est ce qui alimente les courbes, avec un an affiché au maximum.
- Dans la page, le bouton **Actualiser** recharge aussi les cotes directement depuis les sources.
- Le classeur personnel reste dans le navigateur de chaque visiteur. Rien n'est envoyé au dépôt. Exportez-le en CSV pour le sauvegarder.

## Essai sur votre ordinateur

Python 3.9 ou plus récent, sans aucune dépendance :

```
python scripts/build.py
python -m http.server 8000 -d site
```

Puis ouvrez http://localhost:8000.

## À modifier à la main

Tout est dans `site/index.html` :

- `NEXT`, `CAL` et `RUM` : extensions, produits datés et rumeurs.
- `RATES` : taux de tirage par extension.

## Historique fourni

- Cardmarket (tendance) : depuis le 7 juillet 2026.
- TCGplayer : depuis le 30 juin 2026, sans relevé du 22 septembre au 20 octobre 2026.
- Certains points datent d'un à trois jours avant ou après la date affichée, quand le relevé du jour manquait.

## Sources et droits

Catalogue : [TCGdex](https://tcgdex.dev) (MIT). Cotes : guide de prix public de Cardmarket et TCGplayer via [TCGCSV](https://tcgcsv.com), relayés par [pokemon-price-data](https://github.com/ZyzyThePizi/pokemon-price-data), [pokepoke-prices](https://github.com/pamatechapps-png/pokepoke-prices) et [pokesave-data](https://github.com/brentsharon/pokesave-data). Historique : [CardCorpus](https://www.cardcorpus.com), [pkm-card-data](https://github.com/chog-dev/pkm-card-data) et [pokefolio-data](https://github.com/landonrroy/pokefolio-data).

Les prix appartiennent à leurs éditeurs et plusieurs de ces relais n'indiquent pas de licence. Vérifiez leurs conditions avant tout usage commercial.

Outil de fan sans lien avec The Pokémon Company, Nintendo, Cardmarket ou TCGplayer. Les noms et images des cartes appartiennent à leurs détenteurs.
