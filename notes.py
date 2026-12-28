"""What really happened: a short history of every city on the map and every man who commands in the game.
Shown when the player clicks History beside a city's name, or a commander's name. The main source for
almost all of it is Thucydides; Xenophon's Hellenica carries the story on from 411 BC."""

CITIES = {
    # ---- the Athenian empire ----
    "athens": "The largest city in Greece, and head of a naval empire of some two hundred tribute-paying "
              "states. Pericles' plan was to stay behind the Long Walls that joined the city to its harbour at "
              "Piraeus, and to live by the sea. Plague killed perhaps a quarter of her people between 430 and "
              "426 BC. Starved out, she surrendered in the spring of 404 BC.",
    "chalcis": "Chief city of Euboea, the long island that fed Athens once Attica was being ravaged. Athens "
               "first planted settlers on its land in 506 BC, and put down a Euboean revolt in 446 BC. When "
               "the island revolted again in 411 BC, Thucydides says the panic at Athens was greater than "
               "after the disaster in Sicily.",
    "lemnos": "An island taken for Athens by Miltiades about 500 BC and settled with Athenian colonists, who "
              "are found fighting beside Athens from Pylos to Sicily. It lies beside the route of the grain ships coming down from "
              "the Black Sea. Lemnian soldiers served with Cleon at Pylos and at Amphipolis.",
    "naupactus": "A harbour at the mouth of the Corinthian Gulf where Athens had settled Messenian exiles, "
                 "bitter enemies of Sparta, in the 450s BC. From here Phormio's twenty ships twice beat far "
                 "larger Peloponnesian fleets in 429 BC. After the war Sparta drove the Messenians out.",
    "corcyra": "A rich island with one of the three great fleets of Greece. Its quarrel with its mother-city "
               "Corinth, and the alliance it made with Athens in 433 BC, helped to start the war. In 427 BC "
               "its democrats and oligarchs butchered one another in the civil war that Thucydides made a "
               "byword for what faction does to a city.",
    "cephallenia": "The largest of the Ionian islands. Its four cities came over to Athens without a fight in "
                   "the first summer of the war, giving her fleet a station on the sea road round the "
                   "Peloponnese to Corcyra and Italy.",
    "amphipolis": "Founded by Athens in 437 BC on the river Strymon, to command the ship timber of Thrace and "
                  "the gold and silver of Mount Pangaeus. Brasidas took it by surprise in the winter of 424 BC. "
                  "Thucydides the historian, commanding a squadron nearby, arrived too late and was exiled for "
                  "it. Athens never got the city back.",
    "sestos": "The strongest fortress on the Hellespont, and the Athenian fleet's base in the straits. The "
              "last battle of the war, Aegospotami in 405 BC, was fought a short way up the channel: the "
              "Athenian generals had been advised to move their camp to Sestos, and would not.",
    "byzantium": "The gate of the Bosporus, through which the grain of the Black Sea reached Athens. It "
                 "revolted in 411 BC, was won back by Alcibiades in 408 BC, and opened its gates to Lysander "
                 "after Aegospotami.",
    "mytilene": "Chief city of Lesbos, and one of the last allies to keep a fleet of its own. It revolted in "
                "428 BC and was starved out the next year. The Athenian assembly voted to kill every man in "
                "it, then thought again overnight: a second ship, its crew eating at the oars and sleeping in "
                "shifts, arrived just in time to stop the massacre.",
    "chios": "The richest of Athens' allies, with its own fleet and, Thucydides says, more slaves than any "
             "state but Sparta. Its revolt in 412 BC, urged on by Alcibiades, opened the war in Ionia.",
    "samos": "Crushed by Pericles after a revolt in 440 BC, Samos became Athens' most faithful ally and her "
             "naval base in the last years of the war. In 411 BC the fleet here refused to accept the "
             "oligarchs' coup at home. For their loyalty all Samians were granted Athenian citizenship in "
             "405 BC.",
    "miletus": "The greatest city of old Ionia, sacked by the Persians in 494 BC and never quite the same "
               "again. It revolted from Athens in 412 BC and became the Peloponnesian fleet's base. Its "
               "revolt was followed at once by the first of Sparta's treaties with the Persian King.",
    "rhodes": "An island of three Dorian cities, Lindus, Ialysus and Camirus, which went over to the "
              "Peloponnesians in the winter of 412 BC. In 408 BC the three joined to found a single new city, "
              "Rhodes, which grew into one of the great ports of the Greek world.",
    "naxos": "The largest of the Cyclades, and the first ally Athens ever forced to stay in her league, about "
             "470 BC. Athenian settlers were planted on its land afterwards. It stands here for the "
             "tribute-paying islands of the central Aegean.",
    # ---- Sparta and her allies ----
    "sparta": "A cluster of unwalled villages: its men, the Spartans said, were its walls. A few thousand full "
              "citizens trained for nothing but war and lived off the labour of the helots, a subject people "
              "they feared as much as any enemy. Sparta won this war with Persian gold and a fleet, and lost "
              "her supremacy at Leuctra in 371 BC.",
    "gythium": "Sparta's harbour and dockyard on the Laconian Gulf, a long day's march south of the city. An "
               "Athenian fleet under Tolmides burned the docks in 456 BC, a generation before the war.",
    "pylos": "A rocky headland on the coast of Messenia, deserted until Demosthenes fortified it in 425 BC. "
             "The Spartans sent to drive him off were themselves cut off on the island of Sphacteria, and 292 "
             "surrendered, about 120 of them full Spartans. Greece was astonished. Athens held the fort, a "
             "refuge for runaway helots, until 409 BC.",
    "cythera": "An island off the southern tip of Laconia. A Spartan sage had said it would be better for "
               "Sparta if it were sunk beneath the sea, and in 424 BC Nicias proved him right: he seized it "
               "and raided the Laconian coast from it.",
    "corinth": "The great trading city of the Isthmus, with a harbour on each sea and the strongest fleet in "
               "the Peloponnesian League. Her quarrels with Athens over Corcyra and Potidaea drove Sparta to "
               "war. In 404 BC she demanded, with Thebes, that Athens be destroyed. Sparta refused.",
    "sicyon": "Corinth's western neighbour on the Gulf, and a loyal member of the Peloponnesian League that "
              "sent ships to its fleets. After her victory at Mantinea in 418 BC, Sparta made its government "
              "more narrowly oligarchic, to be sure of it.",
    "megara": "A small city squeezed between Athens and Corinth. The Athenian decree shutting Megarians out of "
              "the markets and harbours of her empire was one of the grievances that brought on the war. "
              "Athenian armies ravaged its land twice a year, and in 424 BC seized its port of Nisaea.",
    "thebes": "The leading city of Boeotia, and Athens' oldest enemy on land. A Theban night attack on Plataea "
              "in the spring of 431 BC opened the war; the Boeotians beat the Athenian army at Delium in "
              "424 BC; and in 404 BC Thebes called for Athens to be razed.",
    "delphi": "The sanctuary of Apollo, whose oracle all Greeks consulted. Asked whether they should go to "
              "war, the god is said to have told the Spartans that if they fought with all their might victory would be "
              "theirs, and that he himself would be on their side.",
    "elis": "Guardian of Olympia and its games. Elis fell out with Sparta after the peace of 421 BC, joined "
            "Argos and Athens, and in 420 BC shut the Spartans out of the Olympic festival. The alliance was "
            "broken at Mantinea two years later.",
    "mantinea": "An Arcadian city with a democratic government, restless under Sparta. Before its walls in "
                "418 BC King Agis beat Argos, Mantinea and their Athenian allies in the largest land battle "
                "of the war, and restored Sparta's name as mistress of the field.",
    "epidaurus": "Home of the healing god Asclepius, on the Saronic Gulf opposite Athens. Pericles ravaged its "
                 "land with a great fleet in 430 BC and hoped to take the city, but failed. Argos attacked it "
                 "in 419 BC to open a shorter road to her Athenian allies.",
    "ambracia": "A Corinthian colony in the north-west, and the most warlike of Corinth's allies there. In "
                "426 BC Demosthenes and the Acarnanians destroyed its army in two battles within three days: "
                "the greatest disaster, Thucydides says, to fall on any one Greek city in so short a time "
                "during the war.",
    "leucas": "An island colony of Corinth that sent ships to the Peloponnesian fleets throughout the war. "
              "Demosthenes ravaged its land in 426 BC, but would not stay to besiege the town as his allies "
              "urged: he left to invade Aetolia, where he was defeated.",
    "potidaea": "A Corinthian colony that paid tribute to Athens. Its revolt in 432 BC was one of the causes "
                "of the war; the siege lasted more than two years and cost Athens two thousand talents. "
                "Socrates served in the army there, and saved the life of the young Alcibiades.",
    # ---- neutrals ----
    "argos": "Sparta's ancient rival in the Peloponnese, neutral at first under a thirty-year truce that ran "
             "out in 421 BC. She then led an alliance with Athens, Mantinea and Elis against Sparta, and was "
             "beaten at Mantinea in 418 BC.",
    "larissa": "Chief city of Thessaly, ruled by the Aleuad clan and famous for its horses. Thessalian "
               "cavalry fought beside the Athenians in the first year of the war under an old alliance, "
               "but Thessaly then stayed out of it. Brasidas hurried his army across it in 424 BC before "
               "anyone could stop him.",
    "pella": "A town of the Macedonian plain that became the seat of the kings. In the war years King "
             "Perdiccas II changed sides between Athens and Sparta again and again, and Macedonian timber "
             "built much of the Athenian fleet. His successor Archelaus, king from 413 BC, is generally "
             "thought to have moved the court here from Aegae.",
    "melos": "A small island settled from Sparta that would not join the Athenian empire. Athens besieged it "
             "in 416 BC; when it surrendered the men were killed and the women and children sold as slaves. "
             "Thucydides sets before the siege the Melian Dialogue, in which the Athenians tell the islanders "
             "that the strong do what they can and the weak suffer what they must.",
    "cydonia": "A city of western Crete, where Chania now stands. Crete took no side in the war, though Cretan "
               "archers served in the Athenian armies for pay. In 429 BC a squadron meant to reinforce Phormio "
               "was sent to attack Cydonia first, and reached him late.",
    # ---- smaller places ----
    "plataea": "A small Boeotian city allied to Athens since 519 BC; its men alone stood beside the Athenians "
               "at Marathon. The Theban attack on it in 431 BC opened the war. After a siege of two years the "
               "last defenders surrendered in 427 BC. The Spartans put them to death, and Thebes razed the "
               "town.",
    "aegina": "An island in sight of Piraeus, once Athens' great rival at sea: Pericles called it the eyesore "
              "of the Piraeus. In 431 BC Athens expelled the whole population and settled her own people "
              "there. Lysander brought the Aeginetans home in 405 BC.",
    "eretria": "The second city of Euboea, burned by the Persians in 490 BC for helping the Ionian revolt. Off "
               "its harbour in 411 BC a Peloponnesian fleet caught the Athenians unready and took twenty-two "
               "ships; all Euboea but one town then revolted.",
    "ephesus": "A great Ionian city with a famous temple of Artemis, close to the Persian court at Sardis. "
               "It was lost to Athens in 412 BC and became Lysander's base; from it he went up to Sardis "
               "and won the friendship and the gold of the Persian prince Cyrus. The battle of Notium was "
               "fought off its coast in 406 BC.",
    "tegea": "The strongest city of Arcadia and Sparta's oldest ally, firm on her side throughout this "
             "war, guarding the road north out of Laconia. The Spartan army mustered here before the "
             "battle of Mantinea in 418 BC.",
    # ---- Sicily ----
    "syracuse": "The greatest Greek city of the west: a Corinthian colony, and a democracy as large as Athens. "
                "The Athenian expedition of 415 BC came close to walling it in. Then the Spartan Gylippus "
                "arrived, and by the autumn of 413 BC the whole Athenian force had been destroyed. The "
                "prisoners were left to die in the stone quarries.",
    "catana": "An Ionian city under Mount Etna. In 415 BC Athenian soldiers got in through a badly walled-up "
              "gate while Alcibiades was speaking to its assembly, and it became their base for the war "
              "against Syracuse.",
    "messana": "The city on the strait between Sicily and Italy. The Athenians expected it to be betrayed to "
               "them in 415 BC, but Alcibiades, recalled to stand trial, warned the friends of Syracuse there "
               "as he left, and the plot failed.",
    "himera": "The only Greek city on the north coast of Sicily. Gylippus landed here in 414 BC, raised an "
              "army from the Sicilian cities and marched overland to save Syracuse. Carthage destroyed Himera "
              "in 409 BC.",
    "segesta": "A city of the Elymians, a people of western Sicily who were not Greek. Its appeal for help "
               "against Selinus brought the Athenians to Sicily in 415 BC. Segesta had promised to pay for "
               "the war, and dazzled the Athenian envoys sent to check with borrowed gold and silver "
               "plate: the treasury turned out to hold thirty talents.",
    "selinus": "The westernmost Greek city in Sicily and an ally of Syracuse, whose border war with Segesta "
               "gave Athens her excuse to intervene. In 409 BC a Carthaginian army, called in by Segesta, "
               "stormed and destroyed it.",
    "acragas": "The second city of Sicily, famous for its wealth and its row of temples. It stayed strictly "
               "neutral during the Athenian expedition. Carthage sacked it in 406 BC.",
    "gela": "A Dorian city on the south coast. At a congress here in 424 BC the Syracusan Hermocrates "
            "persuaded the Greeks of Sicily to make peace among themselves and send the Athenians home. Gela "
            "later sent ships and troops to help Syracuse.",
    # ---- beyond Greece ----
    "sardis": "Capital of the Persian province of Lydia, three days' journey from the sea. From here the "
              "satrap Tissaphernes, and from 407 BC the King's son Cyrus, decided the war: Persian gold paid "
              "for the fleets with which Sparta at last beat Athens at sea. The price was the Greek cities of "
              "Asia, handed back to the King.",
}

PEOPLE = {
    "Pericles": "For thirty years the first man in Athens, and the builder of the Parthenon. His plan for the "
                "war was to avoid battle on land, keep the fleet strong and attempt no new conquests while it "
                "lasted. He died of the plague in the autumn of 429 BC. Thucydides thought Athens lost the "
                "war by abandoning his advice.",
    "Phormio": "The best Athenian admiral of his day. In 429 BC, with twenty ships at Naupactus, he beat a "
               "Peloponnesian fleet of forty-seven by rowing rings around it until it fell into confusion, "
               "and soon afterwards beat seventy-seven more. He disappears from the record within a year.",
    "Nicias": "A rich, pious and cautious general, who made the peace of 421 BC that bears his name. Chosen "
              "against his will as one of the three commanders of the Sicilian expedition, he argued against "
              "it in vain. Ill and hesitant, he delayed "
              "the retreat from Syracuse because of an eclipse of the moon, and was put to death after the "
              "surrender in 413 BC.",
    "Demosthenes": "Athens' most inventive general (not the orator of the next century). Beaten in Aetolia in "
                   "426 BC, he learned from it: he destroyed the Ambraciots that winter, fortified Pylos in "
                   "425 BC and planned the capture of the Spartans on Sphacteria. Sent to rescue Nicias at "
                   "Syracuse, he was captured and executed in 413 BC.",
    "Cleon": "The owner of a tannery, and the loudest voice in the assembly once Pericles was dead; Thucydides "
             "and Aristophanes both loathed him. He urged the massacre at Mytilene, refused peace after Pylos, "
             "and boasted that he would take Sphacteria within twenty days, which he did. He was killed "
             "running from Brasidas at Amphipolis in 422 BC.",
    "Alcibiades": "Brilliant, rich, handsome, and trusted by nobody. He talked Athens into the Sicilian "
                  "expedition, was recalled to answer a charge of sacrilege, and fled to Sparta, where he told "
                  "the Spartans how to beat her. He later charmed the Persians, was recalled by the Athenian "
                  "fleet, won at Cyzicus in 410 BC, and went into exile again in 406 BC.",
    "Thrasybulus": "A ship's captain at Samos who rallied the fleet for democracy against the oligarchs' coup "
                   "of 411 BC and brought Alcibiades back. He helped to win the sea fights at Cynossema and "
                   "Cyzicus. After the defeat he led the exiles who overthrew the Thirty Tyrants and restored "
                   "the democracy in 403 BC.",
    "Conon": "The admiral who replaced Alcibiades in 406 BC. At Aegospotami he alone was ready, and got away "
             "with a handful of ships to Cyprus. Eleven years later, commanding a Persian fleet, he destroyed "
             "Sparta's sea power off Cnidus, and came home to rebuild the Long Walls.",
    "Archidamus": "King of Sparta for some forty years, and a guest-friend of Pericles. In 432 BC he warned the "
                  "Spartans that they would leave this war to their children, then led the first invasions of "
                  "Attica as his duty required. The first ten years of fighting are called the Archidamian War "
                  "after him.",
    "Agis": "Son of Archidamus, and king from 427 BC. Nearly disgraced for granting Argos a truce, he redeemed "
            "himself by winning at Mantinea in 418 BC. From 413 BC he held the fort at Decelea in Attica all "
            "year round, and his army helped to starve Athens out in 404 BC.",
    "Brasidas": "The least Spartan of Spartans: quick, daring, and a persuasive speaker. In 424 BC he marched a "
                "small army of helots and hired soldiers the length of Greece to Thrace, and talked or "
                "frightened Athens' subjects there into revolt, Amphipolis among them. He was killed in the "
                "hour of victory outside Amphipolis in 422 BC.",
    "Gylippus": "Sent to Syracuse in 414 BC with four ships, two of them Corinthian, and no army: at first, all "
                "the help Sparta gave. "
                "He arrived as the city was about to discuss surrender, took command, and within little more "
                "than a year had destroyed the Athenian expedition. He was later caught stealing from the silver "
                "Lysander sent home, and fled into exile.",
    "Mindarus": "The Spartan admiral of 411 BC, who moved the war to the Hellespont, where he could cut off Athens' "
                "grain. "
                "Beaten at Cynossema and at Abydos, he was killed at Cyzicus in 410 BC, where the whole "
                "Peloponnesian fleet was lost. His deputy's dispatch home read: 'Ships gone. Mindarus dead. "
                "Men starving. We do not know what to do.'",
    "Lysander": "The admiral who won the war. He gained the friendship and the gold of the Persian prince "
                "Cyrus, beat the Athenian fleet at Notium in 406 BC, and in 405 BC captured almost all of it "
                "on the beach at Aegospotami. He then starved Athens into surrender and set up the Thirty "
                "Tyrants to rule her.",
}
