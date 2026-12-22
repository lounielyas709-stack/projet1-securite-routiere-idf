# Journal des décisions

| Date | Décision | Justification |
|---|---|---|
| 27/10/2026 | Territoire : Île-de-France (8 départements) | Volume suffisant pour étudier les accidents graves (environ 270 tués par an) ; un département seul en compte quelques dizaines. |
| 27/10/2026 | Période : 2019 à 2024 | Période conseillée par la fiche ; évite la rupture de définition du « blessé hospitalisé » de 2018. |
| 16/11/2026 | Rôles fixes plutôt que tournants | Cahier des charges reçu le 26/10 ; avec trois semaines de travail, une rotation coûterait plus qu'elle n'apporte. Chacun garde un axe d'analyse de bout en bout. |
| 16/11/2026 | Python 3.11 minimum, versions figées dans `requirements.txt` | scipy 1.17.1 retenu car les versions suivantes exigent Python 3.12. |
| 18/11/2026 | Axes : Où pour Elyas, Quand pour Alexandre, Conditions pour David, Qui pour Selyan | Un axe par personne, pour que chacun présente et défende son propre code à la revue. |
| 18/11/2026 | Tableau de bord partagé : David fait la structure et les filtres, Selyan les indicateurs clés | C'est la plus grosse pièce commune ; à deux, elle avance pendant que chacun mène son axe. |
| 18/11/2026 | Traitements de ANO-01, ANO-06, ANO-08 et ANO-09 | Détail dans `docs/anomalies.md`. |
| 19/11/2026 | ANO-01 : une ligne `lieux` par accident, la plus renseignée | Les lignes en plus sont les autres voies d'une intersection ; le choix déplace la répartition des `vma` de moins d'un point. |
| 20/11/2026 | Une seule population par département pour les 6 années | geo.api.gouv.fr ne sert que les populations légales les plus récentes ; la population d'un département varie de moins de 1 % par an, l'erreur sur les taux reste faible. |
| 06/12/2026 | H5 : avant = janvier 2019 à février 2020, après = septembre 2021 à décembre 2024, mars 2020 à août 2021 exclu | Le Covid perturbe le trafic jusqu'à l'été 2021, et la mesure date du 30/08/2021. Les deux périodes n'ayant pas la même durée, on compare des moyennes par mois. |
| 06/12/2026 | H5 testée par un khi-deux sur les totaux zone × période | Il teste si la part de Paris dans les accidents de Paris et de la petite couronne a changé entre avant et après, ce qui revient à demander si Paris a évolué autrement que la petite couronne. |
| 22/12/2026 | H1 : nuit = `lum` 3, 4 et 5, jour = `lum` 1, crépuscule et aube (`lum` 2) hors du test | H1 oppose la nuit au jour ; le crépuscule et l'aube sont affichés à part pour ne pas brouiller la comparaison. |
