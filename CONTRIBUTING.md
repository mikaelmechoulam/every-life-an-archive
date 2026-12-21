# Contribuer à la charte · Contributing

[Charte](04-charter/README.md) · [Draft charter](04-charter/README.en.md) · [New issue](https://github.com/mikaelmechoulam/every-life-an-archive/issues/new/choose)

Sans compte GitHub, [contactez Mikaël Mechoulam sur LinkedIn](https://www.linkedin.com/in/mikael-m-545a722/). Vous pouvez copier vos avis depuis la charte et les coller dans votre message si votre compte le permet. Le site ne les envoie pas. Utilisez des exemples fictifs.

Choisissez un article et dites ce que vous changeriez. Une formulation, une difficulté rencontrée ou un exemple de test suffit. Pour signaler une initiative, indiquez une source publique et ce qu’elle permet de comprendre. Les contributions en français et en anglais sont bienvenues.

**Les issues sont publiques.** Utilisez un cas fictif. Gardez les noms de personnes privées, les coordonnées, les correspondances, les archives et les formulaires remplis hors de GitHub. Le [site](https://every-life-an-archive.socialblackbird.chatgpt.site/charter.html#charter) permet de télécharger vos remarques pour les partager en privé avec votre interlocuteur. Il ne les envoie à personne.

**English** — [Contact Mikaël Mechoulam on LinkedIn](https://www.linkedin.com/in/mikael-m-545a722/) without a GitHub account. Copy your comments from the charter and paste them into your message if your account allows it. Use fictional examples.

Pick one article and suggest wording, a practical obstacle or a test. To add a reference, include a public source. Issues are public. Use fictional examples and keep personal information, correspondence, completed forms and personal archives off GitHub. You can also [download your review](https://every-life-an-archive.socialblackbird.chatgpt.site/charter.html#charter) and share it privately yourself.

## Mettre à jour les documents du dépôt

La version publiée du site sert de référence pour les deux guides pratiques, les 27 fonctions réparties par niveau, les neuf articles, les fonctions des signataires, les tests, les exemples de preuves, les métadonnées, les douze exemples et le kit ZIP. Le script utilise la bibliothèque standard de Python 3. Il compare les fichiers par défaut. Depuis la racine du dépôt, après publication, exécuter au besoin les étapes suivantes.

```sh
python3 tools/sync_site.py
python3 tools/sync_site.py --write
git diff --stat
python3 tools/sync_site.py
```

Le contrôle renvoie 0 si les fichiers concordent et 1 si un écart existe. En cas d’erreur de lecture, vérifier le message avant de poursuivre. L’option `--dist chemin/vers/dist` permet de travailler sur les fichiers du site en local. L’option `--write` remplace les neuf fichiers générés, dont les deux grilles vierges. Pour une nouvelle version du site, copier les deux fichiers checklist-*.csv générés depuis 04-charter vers le répertoire publié avant le déploiement. Conserver les grilles remplies et les preuves dans un espace privé. Sauvegarder d’éventuelles propositions locales avant de l’utiliser.

Les deux présentations, les notes, les exercices, le projet d’atelier et la feuille de route font l’objet d’une relecture éditoriale. Pour modifier une clause, discuter d’abord le changement, mettre à jour le site puis régénérer les documents. Le script ne publie rien et ne crée aucun commit.
