import random
import unicodedata

import discord
import ezcord
from discord.ext import commands


HANGMAN_WORDS = (
    "abenteuer", "bibliothek", "eichhoernchen", "geburtstag", "handschuhe",
    "kartoffel", "kuestenstadt", "lieblingsfilm", "regenbogen", "schluessel",
    "sonnenschein", "sternwarte", "tastatur", "wellenbrecher", "zirkuszelt",
    "abfahrt", "abenteuerpark", "abendessen", "adlerhorst", "ampellicht",
    "ananas", "anhalter", "ankunft", "apfelbaum", "arbeitsplatz",
    "armbanduhr", "arztpraxis", "atemzug", "aufzug", "augenblick",
    "ausstellung", "autobahn", "badezimmer", "backofen", "bahnsteig",
    "balkonien", "bananenbrot", "basketball", "bauernhof", "baumhaus",
    "bedienung", "begegnung", "behaelter", "beobachtung", "bergwanderung",
    "berufsschule", "besenstiel", "blumengarten", "blumenstrauss", "bohnenstange",
    "bratkartoffel", "briefkasten", "brillenglas", "buchhandlung", "buecherregal",
    "buehnenlicht", "buergersteig", "butterkeks", "dachboden", "dampflok",
    "dattelpalme", "denkmalpflege", "dichterin", "donnerwetter", "drachenboot",
    "drehtuer", "dschungelbuch", "einkaufsliste", "eisbecher", "eisenbahn",
    "elefantenohr", "elfenbein", "empfangshalle", "enteignung", "erdbeerkuchen",
    "erfindergeist", "fahrkarte", "fahrradhelm", "familienfest", "fantasiefigur",
    "ferienhaus", "feuerwehr", "filmprojektor", "fischstaebchen", "flaschenpost",
    "fledermaus", "flussufer", "formelsammlung", "fotokamera", "freizeitpark",
    "fruehstueck", "fundbuero", "fussballplatz", "gaensebluemchen", "gartenschere",
    "gebirgspfad", "geheimschrift", "geigenkasten", "gemuesesuppe", "geschirrspueler",
    "gluehwuermchen", "goldfischglas", "gummistiefel", "haengematte", "hafenrundfahrt",
    "haushaltsbuch", "heissluftballon", "herbstlaub", "herzklopfen", "honigglas",
    "huehnerstall", "hundeleine", "hustensaft", "inselurlaub", "jahrmarkt",
    "kaffeetasse", "kakao", "kaleidoskop", "kaminfeuer", "kaninchenbau",
    "karussell", "kassenzettel", "kaugummiautomat", "kellerfenster", "kerzenlicht",
    "kindergarten", "kirchturm", "klappstuhl", "kleiderschrank", "klimaanlage",
    "knoblauchzehe", "koenigreich", "kompassnadel", "konfettiregen", "kopfhoerer",
    "korkenzieher", "kristallglas", "kuhlschrank", "kugelschreiber", "kulturzentrum",
    "lagerfeuer", "landkarte", "laubbaum", "lebensmittel", "leuchtturm",
    "liegestuhl", "limonade", "loewenzahn", "luftschloss", "maerchenbuch",
    "maeusejagd", "magnetfeld", "marmeladenglas", "maschinenraum", "meeresbrise",
    "mehlwurm", "meisterwerk", "melodie", "mikrowelle", "mondschein",
    "morgenmantel", "motorradhelm", "nachtigall", "nachbarschaft", "nagellack",
    "nashornkaefer", "naturkunde", "nebelwolke", "nervenkitzel", "notausgang",
    "obstgarten", "ofenrohr", "olivenbaum", "orchestergraben", "osterglocke",
    "palmenstrand", "papageienfeder", "papierflieger", "parkplatzsuche", "passwort",
    "pferdestall", "pfirsichbaum", "picknickkorb", "piratenschiff", "plueschtier",
    "postkarte", "puddingpulver", "quallenarm", "quarkkuchen", "querflieger",
    "rathausplatz", "raumschiff", "rechenaufgabe", "reissverschluss", "rezeptbuch",
    "rhabarber", "rinderbraten", "ritterburg", "rodelbahn", "rostbraten",
    "rucksacktour", "saebelrasseln", "salzstreuer", "sandburg", "sauerteigbrot",
    "schachbrett", "schatzkarte", "schlafanzug", "schmetterling", "schneebesen",
    "schneeflocke", "schokoladenkuchen", "schornstein", "schreibmaschine", "schulranzen",
    "schwimmbad", "seifenblase", "seitenstrasse", "selbstvertrauen", "sicherheitsgurt",
    "silberbesteck", "singvogel", "sommerferien", "spielplatz", "sprachkurs",
    "stadtbibliothek", "staubsauger", "steinpilz", "strandkorb", "stromausfall",
    "suchmaschine", "tannenbaum", "taschenlampe", "taucherbrille", "teezeremonie",
    "teigschaber", "telefonzelle", "terminkalender", "tiefkuehltruhe", "tintenfisch",
    "tischdecke", "traubensaft", "treppenhaus", "turnschuh", "ueberraschung",
    "uhrenmacher", "umkleidekabine", "unwetterwarnung", "urlaubsort", "vampirgeschichte",
    "veranstaltung", "versteckspiel", "vogelhaus", "vorlesebuch", "wanderkarte",
    "wasserfall", "wechselgeld", "weihnachtsmarkt", "weltreise", "wetterbericht",
    "wetterleuchten", "wiesenschaum", "windschutzscheibe", "winterjacke", "wolkenkratzer",
    "zahnbuerste", "zaubertrick", "zeitmaschine", "zimtschnecke", "zollkontrolle",
)
HANGMAN_STAGES = (
    """```
 +---+
 |   |
     |
     |
     |
=======
```""",
    """```
 +---+
 |   |
 O   |
     |
     |
=======
```""",
    """```
 +---+
 |   |
 O   |
 |   |
     |
=======
```""",
    """```
 +---+
 |   |
 O   |
 /|   |
     |
=======
```""",
    """```
 +---+
 |   |
 O   |
 /|\\  |
     |
=======
```""",
    """```
 +---+
 |   |
 O   |
 /|\\  |
 /    |
=======
```""",
    """```
 +---+
 |   |
 O   |
 /|\\  |
 / \\  |
=======
```""",
)

class WordGames(ezcord.Cog, group="fun"):
    def __init__(self, bot):
        self.bot = bot
        self.active_hangman = set()

    @commands.slash_command(name="hangman", description="Starte eine gemeinsame Hangman-Runde im Kanal.")
    async def hangman(self, ctx: discord.ApplicationContext):
        channel_id = ctx.channel_id
        if channel_id in self.active_hangman:
            await ctx.respond("In diesem Kanal läuft bereits eine Hangman-Runde.", ephemeral=True)
            return

        self.active_hangman.add(channel_id)
        view = HangmanView(lambda: self.active_hangman.discard(channel_id))
        await ctx.respond(view.render(), view=view)
        view.message = await ctx.interaction.original_response()


def setup(bot):
    bot.add_cog(WordGames(bot))
