# Builds PvP - Sedix Macro

Fichier : `builds_pvp.json` (chargé automatiquement dans la page **Combos**).

Ces séquences viennent d'un guide communautaire de combos PvP (Dough, Ice, Rumble, Dragon,
Kitsune, Portal, Control, Dark, Sand, Blizzard). Ce sont des POINTS DE DÉPART : la macro presse
les touches dans l'ordre mais ne vise pas, ne lit pas la distance et ne sait pas si un coup a touché.

## Emplacements de la barre d'objets (hotbar)

Chaque combo suppose que tu ranges tes objets dans cet ordre. Si le tien est différent,
change les numéros `["tool", "N"]` dans le fichier (ou range ta hotbar comme ci-dessous).

- **PvP · Dough+Godhuman+CDK** : slot 1 = Godhuman, slot 2 = Dough, slot 3 = CDK
- **PvP · Ice+DragonTrident+Godhuman** : slot 1 = Godhuman, slot 2 = Ice, slot 3 = DragonTrident
- **PvP · Rumble+CDK+Godhuman** : slot 1 = Godhuman, slot 2 = Rumble, slot 3 = CDK
- **PvP · Dragon+SharkAnchor+Godhuman** : slot 1 = Godhuman, slot 2 = Dragon, slot 3 = SharkAnchor
- **PvP · Kitsune+Godhuman+SharkAnchor** : slot 1 = Godhuman, slot 2 = Kitsune, slot 3 = SharkAnchor
- **PvP · Portal+GravityCane+Godhuman** : slot 1 = Godhuman, slot 2 = Portal, slot 3 = GravityCane, slot 4 = SkullGuitar
- **PvP · Control+TTK+ElectricClaw** : slot 1 = ElectricClaw, slot 2 = Control, slot 3 = TTK, slot 4 = Kabucha
- **PvP · Dark+CDK+Godhuman** : slot 1 = Godhuman, slot 2 = Dark, slot 3 = CDK
- **PvP · Sand+SpikeyTrident+Godhuman** : slot 1 = Godhuman, slot 2 = Sand, slot 3 = SpikeyTrident, slot 4 = Kabucha
- **PvP · Blizzard+GBlade+DeathStep** : slot 1 = DeathStep, slot 2 = Blizzard, slot 3 = GravityBlade, slot 4 = Kabucha

## Réglages à faire

- Les pauses (0.30 s entre deux coups, 0.35 s pour les coups maintenus) sont une base : augmente-les si tes
  coups sont annulés (ping élevé), diminue-les si le combo est trop lent.
- Les cooldowns dépendent de ta maîtrise : un coup pas encore débloqué ne sortira pas.
- Garde un combo qui commence par un étourdissement ou un coup qui casse l'Instinct, finis par le coup
  avec le plus de recul (end lag), et ne lance rien pendant un coup maintenu si tu es touché.
- Édite le fichier pour changer les touches, ou utilise la page **Recorder** pour enregistrer ta version.
