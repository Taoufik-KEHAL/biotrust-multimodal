# Données de test

Les données biométriques de test **ne sont pas versionnées** : le dépôt est public, certaines
licences interdisent la redistribution, et une photo ou une voix reste une donnée personnelle
même dans un jeu public. La CI bloque tout fichier `.jpg`, `.png`, `.wav` ou `.mp3`.

Chaque membre les génère en local avec le script :

```bash
pip install scikit-learn soundfile
python tests/fixtures/download.py --personnes 10 --echantillons 5
```

## Sources

| Modalité | Jeu de données | Licence | Pourquoi |
|----------|----------------|---------|----------|
| Visage | Labeled Faces in the Wild (LFW), version alignée « funneled » | Usage réservé à la recherche | Jeu de référence en vérification faciale, plusieurs photos par personne |
| Voix | Mini LibriSpeech `dev-clean-2` (OpenSLR 31) | CC BY 4.0 | Plusieurs extraits par locuteur, déjà en 16 kHz |

Liens : http://vis-www.cs.umass.edu/lfw/ et https://www.openslr.org/31/

## Sujets virtuels (chimériques)

Il n'existe pas de jeu libre contenant le visage **et** la voix des mêmes personnes.
Le script associe donc, de façon déterministe, une personne de LFW et un locuteur de
LibriSpeech pour former chaque sujet virtuel (`sujet_01`, `sujet_02`…). La correspondance est
dans `sujets.csv`.

C'est la pratique habituelle en recherche multimodale, mais c'est une **limite à indiquer dans
le rapport** : l'évaluation ne mesure pas les corrélations réelles entre le visage et la voix
d'une même personne.

## Structure générée

```
tests/fixtures/
├── visage/sujet_01/1.jpg … 5.jpg
├── voix/sujet_01/1.wav … 5.wav     (16 kHz, mono)
├── sujets.csv
└── .cache/                          (archives téléchargées)
```

## Utilisation pour l'évaluation (P1, P2)

Pour chaque sujet : l'échantillon `1` sert à l'enrôlement, les échantillons `2` à `5` aux
tentatives **authentiques** ; les échantillons des autres sujets servent aux tentatives
**d'imposteurs**. On en déduit FAR, FRR et EER par modalité, puis pour la fusion.
