#!/usr/bin/env python3
"""Generate a fresh, child-safe Bruno Tales episode using local Qwen3."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# Story pipeline hardening test — deterministic fallback and no-repeat plan bank.
# Cloud compatibility test: 42 curated plans, Python 3.11-safe prompt syntax.
MODEL_DEFAULT = "Qwen/Qwen3-1.7B-GGUF:Q8_0"
BRUNO_ANCHOR = (
    "Bruno must match the user-approved reference image exactly: a small fluffy "
    "caramel-brown teddy bear cub, large round head, rounded ears with soft pink "
    "inner ears, large glossy dark-brown eyes, cream muzzle and cheeks, small dark "
    "brown nose and a gentle smile. He wears a teal-green collared short-sleeved "
    "shirt, a khaki-beige safari vest with front pockets and visible stitching, "
    "brown backpack shoulder straps with small buckles, and a small brass compass "
    "pendant at the center of his chest. Keep this design unchanged in every scene. "
    "No blue T-shirt, green scarf, yellow backpack, blue eyes, hat, or shoes."
)

PLANS = [
    {
        "title": "Bruno and the Tiny Bridge",
        "outline": "A tiny snail wants to cross a shallow woodland stream to reach a fresh green patch. Bruno helps make a safe little bridge from broad stones beside the bank.",
        "friend": "a tiny garden snail", "setting": "a shallow woodland stream",
        "goal": "reach a fresh green patch on the other side",
        "problem": "the stepping stones are too far apart",
        "clue": "several broad, flat stones beside the bank",
        "tool": "the flat stones, one at a time",
        "result": "the snail reaches the green patch and waves happily",
        "lesson": "patient teamwork makes small steps possible",
        "tags": ["snail", "bridge", "stepping stones", "crossing"]
    },
    {
        "title": "Bruno and the Lantern with No Light",
        "outline": "A young hedgehog is preparing a lantern walk, but the paper lantern looks plain in the evening. Bruno helps decorate it with safe flowers and colorful leaves, without using candles or fire.",
        "friend": "a young hedgehog", "setting": "a little clearing at sunset",
        "goal": "make a lantern for the evening walk",
        "problem": "the paper lantern has no light and looks plain",
        "clue": "bright fallen leaves and flower shapes nearby",
        "tool": "colorful leaves and flower shapes as decorations",
        "result": "the hedgehog proudly carries a beautiful decorated lantern",
        "lesson": "imagination can brighten an ordinary day",
        "tags": ["lantern", "hedgehog", "decoration", "sunset"]
    },
    {
        "title": "Bruno's Windy-Day Kite",
        "outline": "A rabbit's kite keeps tumbling in a gusty meadow. Bruno helps the rabbit build a small low-flying kite and take turns guiding it safely.",
        "friend": "a playful rabbit", "setting": "a breezy meadow",
        "goal": "fly a little handmade kite",
        "problem": "the strong breeze keeps turning the kite sideways",
        "clue": "a sheltered spot behind a low hedge",
        "tool": "a short ribbon tail and a light paper frame",
        "result": "the little kite glides gently above the grass",
        "lesson": "trying a new plan can turn frustration into fun",
        "tags": ["kite", "rabbit", "wind", "meadow"]
    },
    {
        "title": "Bruno and the Sleepy Bee",
        "outline": "A tired bee needs a quiet place to rest after a long morning among flowers. Bruno helps find a calm patch of blossoms and gives the bee space to rest.",
        "friend": "a sleepy honeybee", "setting": "a sunny flower garden",
        "goal": "find a quiet place for a short rest",
        "problem": "the busiest flowers are full of noise and movement",
        "clue": "a peaceful corner with soft clover blossoms",
        "tool": "a calm flower patch and a little shade",
        "result": "the bee rests peacefully and later buzzes off refreshed",
        "lesson": "everyone needs time to pause and recharge",
        "tags": ["bee", "rest", "clover", "garden"]
    },
    {
        "title": "Bruno's Missing Music Note",
        "outline": "A young songbird forgets the tune for the forest concert. Bruno helps the bird listen to raindrops, rustling leaves, and acorns to find a new melody.",
        "friend": "a young songbird", "setting": "the forest music stage",
        "goal": "remember a tune for the woodland concert",
        "problem": "the first music note has slipped from the bird's memory",
        "clue": "a gentle rhythm in the raindrops and rustling leaves",
        "tool": "the sounds of nature as a new rhythm",
        "result": "the bird sings a fresh tune with confidence",
        "lesson": "a new idea can grow when we listen closely",
        "tags": ["songbird", "music", "concert", "melody"]
    },
    {
        "title": "Bruno and the Pebble Painter",
        "outline": "An otter wants to decorate a riverside pebble garden. Bruno helps arrange smooth stones and fallen leaves into patterns without taking anything living.",
        "friend": "a cheerful river otter", "setting": "a quiet bend in the river",
        "goal": "create a pretty pebble garden",
        "problem": "the stones all look the same when piled together",
        "clue": "different shapes and colors among the smooth pebbles",
        "tool": "pebbles and fallen leaves arranged in patterns",
        "result": "the riverbank becomes a lovely little pebble garden",
        "lesson": "creativity helps us notice beauty in simple things",
        "tags": ["otter", "pebbles", "patterns", "river"]
    },
    {
        "title": "Bruno's Snowflake Surprise",
        "outline": "On the first gentle snowfall, Bruno helps a young fox notice how every snowflake has a different shape. They make a little snowflake gallery using drawings.",
        "friend": "a curious young fox", "setting": "a snowy forest clearing",
        "goal": "make a gallery of snowflake shapes",
        "problem": "the snowflakes melt before they can be studied",
        "clue": "each flake leaves a different pattern on a dark mitten",
        "tool": "simple drawings on a sheet of blue paper",
        "result": "the fox makes a gallery of wonderfully different snowflakes",
        "lesson": "small details make the world special",
        "tags": ["snowflake", "fox", "winter", "snow"]
    },
    {
        "title": "Bruno and the Garden of Big Feelings",
        "outline": "A young rabbit feels impatient because garden seedlings grow slowly. Bruno helps the rabbit care for the plants and understand that growth takes time.",
        "friend": "a young rabbit", "setting": "a little vegetable garden",
        "goal": "help the seedlings grow tall",
        "problem": "the tiny plants seem to change very slowly",
        "clue": "a new green leaf at the edge of one seedling",
        "tool": "gentle watering and a simple growth chart",
        "result": "the rabbit notices a new leaf and feels proud",
        "lesson": "good things often need patience and care",
        "tags": ["garden", "seedlings", "rabbit", "watering"]
    },
    {
        "title": "Bruno's Acorn Delivery",
        "outline": "A squirrel needs to deliver acorns to several tree hollows before sunset. Bruno helps make a simple map so the squirrel can remember each stop.",
        "friend": "a busy red squirrel", "setting": "a path winding between old oak trees",
        "goal": "deliver acorns to different tree hollows",
        "problem": "the squirrel keeps forgetting which hollow comes next",
        "clue": "a mossy stone near the first tree",
        "tool": "a simple leaf map with clear marks",
        "result": "every acorn reaches the right hollow before sunset",
        "lesson": "a little planning makes teamwork easier",
        "tags": ["squirrel", "acorns", "map", "delivery"]
    },
    {
        "title": "Bruno and the Quiet Drum",
        "outline": "A shy badger wants to join the forest band but worries about making a loud sound. Bruno helps the friends find a gentle rhythm everyone can play.",
        "friend": "a shy young badger", "setting": "a small woodland music circle",
        "goal": "join the forest band",
        "problem": "the badger is worried the drum will be too loud",
        "clue": "a soft tapping rhythm made by falling seeds",
        "tool": "quiet taps and a slow shared beat",
        "result": "the badger joins the music with a gentle rhythm",
        "lesson": "everyone can contribute in their own way",
        "tags": ["badger", "drum", "music", "rhythm"]
    },
    {
        "title": "Bruno's Rainbow Puddle",
        "outline": "After a rain shower, Bruno and a duck explore rainbow reflections in puddles and help a little frog find its favorite pond.",
        "friend": "a little green frog", "setting": "a path dotted with rain puddles",
        "goal": "find the frog's favorite pond",
        "problem": "the rain has made several puddles look alike",
        "clue": "a rainbow reflection beside a patch of reeds",
        "tool": "the frog's memory and a row of familiar reeds",
        "result": "the frog finds its pond and gives a joyful hop",
        "lesson": "careful observation can help us find our way",
        "tags": ["rainbow", "puddle", "frog", "pond"]
    },
    {
        "title": "Bruno and the Paper Boat Parade",
        "outline": "A mouse wants to hold a tiny stream parade. Bruno helps fold leaf boats from fallen leaves and plans a gentle parade along the stream edge.",
        "friend": "a cheerful field mouse", "setting": "a calm streamside picnic spot",
        "goal": "organize a tiny boat parade",
        "problem": "the mouse has no boats for the celebration",
        "clue": "large fallen leaves with strong veins",
        "tool": "folded fallen leaves and a safe shallow runnel",
        "result": "the leaf boats float past the friends in a cheerful parade",
        "lesson": "sharing a simple idea can bring everyone together",
        "tags": ["mouse", "leaf boat", "parade", "stream"]
    },
    {
        "title": "Bruno's Starry Picnic",
        "outline": "Clouds cover the sky just before a planned stargazing picnic. Bruno and friends make a star map from memory and wait together for the clouds to part.",
        "friend": "a curious little fox", "setting": "a hilltop picnic blanket",
        "goal": "enjoy a night of stargazing",
        "problem": "soft clouds cover the stars",
        "clue": "the shape of the Big Dipper remembered by the fox",
        "tool": "a hand-drawn star map and patient waiting",
        "result": "a clear patch opens and the friends spot their favorite stars",
        "lesson": "good company can make waiting worthwhile",
        "tags": ["stars", "picnic", "clouds", "star map"]
    },
    {
        "title": "Bruno and the Helpful Shadow",
        "outline": "A little lamb mistakes its long evening shadow for a stranger. Bruno shows how shadows change shape and turns the worry into a playful shadow game.",
        "friend": "a little lamb", "setting": "a sunny hill at late afternoon",
        "goal": "understand a strange shape on the path",
        "problem": "the lamb thinks its long shadow is someone following it",
        "clue": "the shadow moves when the lamb moves",
        "tool": "sunlight and a playful shadow game",
        "result": "the lamb laughs as it makes funny shadow shapes",
        "lesson": "understanding something new can turn worry into curiosity",
        "tags": ["shadow", "lamb", "sunset", "silhouette"]
    },
    {
        "title": "Bruno's Floating Garden",
        "outline": "An otter wants to make a tiny floating garden beside the river. Bruno helps arrange fallen leaves and discover which seeds travel on the water.",
        "friend": "a thoughtful river otter", "setting": "a calm bend in the river",
        "goal": "make a tiny floating garden",
        "problem": "the first leaf raft tips to one side",
        "clue": "a broad leaf that floats steadily",
        "tool": "a balanced leaf raft and a few fallen seeds",
        "result": "a tiny floating garden drifts gently along the bank",
        "lesson": "experiments help us learn what works",
        "tags": ["floating", "garden", "otter", "seeds"]
    },
    {
        "title": "Bruno and the Museum of Little Things",
        "outline": "On a rainy afternoon, forest friends create a tiny museum of ordinary treasures: a feather, a smooth stone, and a curled leaf.",
        "friend": "a thoughtful field mouse", "setting": "a cozy treehouse room during rain",
        "goal": "create a tiny museum",
        "problem": "the friends think only rare things are worth showing",
        "clue": "a feather, smooth stone, and curled leaf",
        "tool": "small labels and a shared display shelf",
        "result": "visitors enjoy the little museum and tell their own stories",
        "lesson": "ordinary things can hold wonderful memories",
        "tags": ["museum", "feather", "stone", "leaf"]
    },
    {
        "title": "Bruno's Berry Basket Mix-Up",
        "outline": "Two friends mix up their berry baskets before a picnic. Bruno helps sort them fairly and reminds everyone to ask before assuming.",
        "friend": "a squirrel and a rabbit", "setting": "a picnic clearing near berry bushes",
        "goal": "prepare the baskets for a shared picnic",
        "problem": "the friends cannot remember which basket belongs to whom",
        "clue": "a tiny ribbon tied to one handle",
        "tool": "careful questions and matching basket labels",
        "result": "the baskets are sorted and everyone shares the picnic",
        "lesson": "asking kindly is better than guessing",
        "tags": ["berries", "basket", "picnic", "sharing"]
    },
    {
        "title": "Bruno and the First Spring Bud",
        "outline": "Bruno notices one early bud and helps friends look for gentle signs of spring without picking any plants.",
        "friend": "a curious young deer", "setting": "a woodland path after winter",
        "goal": "find the first signs of spring",
        "problem": "the forest still looks brown and quiet",
        "clue": "a tiny green bud on a branch",
        "tool": "careful looking and a simple nature notebook",
        "result": "the friends spot several new signs of spring",
        "lesson": "hope can begin with one small sign",
        "tags": ["spring", "bud", "deer", "blossom"]
    },
    {
        "title": "Bruno's Little Library",
        "outline": "A young fox wants to share favorite stories. Bruno and friends create a weather-safe book nook and take turns reading.",
        "friend": "a book-loving young fox", "setting": "a sheltered corner of the treehouse",
        "goal": "share favorite stories with friends",
        "problem": "the books need a dry and tidy place",
        "clue": "an unused wooden shelf under the roof",
        "tool": "a small shelf and a turn-taking reading list",
        "result": "the friends open a cozy little story corner",
        "lesson": "stories become more special when shared",
        "tags": ["library", "fox", "books", "reading"]
    },
    {
        "title": "Bruno and the Echoing Hill",
        "outline": "Bruno hears his own voice echo from a hill and helps a curious lamb discover how echoes work through a gentle call-and-response game.",
        "friend": "a curious young lamb", "setting": "a grassy hill above the forest",
        "goal": "understand the funny repeated sound",
        "problem": "the lamb thinks another animal is hiding nearby",
        "clue": "the sound repeats after Bruno calls",
        "tool": "a gentle call-and-response game",
        "result": "the lamb learns to make its own cheerful echo",
        "lesson": "curiosity helps us understand the world",
        "tags": ["echo", "hill", "lamb", "voice"]
    },
    {
        "title": "Bruno and the Wooden Puzzle",
        "outline": "A young mole has a wooden forest puzzle but cannot find where one piece belongs. Bruno helps compare the shapes and notice a small detail in the picture.",
        "friend": "a thoughtful young mole", "setting": "a cozy treehouse table",
        "goal": "finish a wooden picture puzzle",
        "problem": "one piece seems to fit nowhere",
        "clue": "a tiny painted leaf that matches the picture corner",
        "tool": "the picture clues and a careful turn of the piece",
        "result": "the last piece fits and the forest picture is complete",
        "lesson": "looking closely can reveal the answer",
        "tags": ["mole", "wooden puzzle", "piece", "picture"]
    },
    {
        "title": "Bruno and the Floating Feather",
        "outline": "A young duck wonders why a feather drifts differently from a leaf in a gentle breeze. Bruno helps compare how the two light objects move through the air.",
        "friend": "a curious young duck", "setting": "a grassy bank beside a pond",
        "goal": "understand how a feather travels on the breeze",
        "problem": "the feather keeps turning and drifting away",
        "clue": "the feather's soft, wide shape",
        "tool": "two fallen objects and a gentle breeze",
        "result": "the duck discovers how the feather glides and twirls",
        "lesson": "careful experiments make learning fun",
        "tags": ["duck", "feather", "breeze", "experiment"]
    },
    {
        "title": "Bruno's Forest Post Office",
        "outline": "A field mouse wants to deliver cheerful notes to forest friends but has mixed up the envelopes. Bruno helps sort them by the simple picture marks on each one.",
        "friend": "a busy field mouse", "setting": "a little wooden post nook",
        "goal": "deliver friendly notes to the right friends",
        "problem": "the envelopes have become mixed up",
        "clue": "a small picture mark on every envelope",
        "tool": "three labeled piles and a simple delivery list",
        "result": "each note reaches the friend it was meant for",
        "lesson": "being organized helps us care for others",
        "tags": ["post office", "mouse", "letters", "delivery"]
    },
    {
        "title": "Bruno and the Quiet Corner",
        "outline": "A young fox feels overwhelmed by a busy forest picnic. Bruno helps the friends prepare a calm little corner where anyone can rest before joining the games again.",
        "friend": "a thoughtful young fox", "setting": "a lively forest picnic",
        "goal": "find a peaceful place to take a short break",
        "problem": "the picnic games feel too busy and loud",
        "clue": "a shady spot beneath a broad fern",
        "tool": "a soft blanket and a few quiet picture books",
        "result": "the fox feels rested and happily returns to the group",
        "lesson": "it is okay to ask for a quiet moment",
        "tags": ["fox", "quiet corner", "picnic", "rest"]
    },
    {
        "title": "Bruno's Paper Garden",
        "outline": "A squirrel wants to brighten a rainy treehouse window. Bruno helps fold colorful paper flowers and arrange them into a cheerful paper garden.",
        "friend": "an artistic young squirrel", "setting": "a treehouse window on a rainy day",
        "goal": "make a bright garden decoration indoors",
        "problem": "the rain keeps everyone inside",
        "clue": "a basket of colorful paper scraps",
        "tool": "simple paper folds and a tidy window display",
        "result": "the window becomes a cheerful paper garden",
        "lesson": "creativity can make any day brighter",
        "tags": ["paper garden", "squirrel", "folding", "rain"]
    },
    {
        "title": "Bruno and the Wobbly Wheelbarrow",
        "outline": "A beaver's little wheelbarrow wobbles when carrying pinecones. Bruno helps spread the load evenly and test it slowly on a flat path.",
        "friend": "a careful young beaver", "setting": "a flat woodland path",
        "goal": "move a basket of pinecones steadily",
        "problem": "the small wheelbarrow tips to one side",
        "clue": "all the heavy pinecones are on the same side",
        "tool": "a balanced basket and a slow test along the path",
        "result": "the wheelbarrow rolls smoothly to the storage nook",
        "lesson": "balance and patience make a job easier",
        "tags": ["beaver", "wheelbarrow", "balance", "pinecones"]
    },
    {
        "title": "Bruno's Rainy Roof Drip",
        "outline": "A young owl hears a drip inside the covered reading nook after rain. Bruno helps find the spot where a leaf has slipped from the roof edge and asks the forest helper to fix it.",
        "friend": "a young owl", "setting": "a covered forest reading nook",
        "goal": "keep the storybooks dry",
        "problem": "a raindrop keeps falling near the book shelf",
        "clue": "a loose leaf caught at the roof edge",
        "tool": "a dry cloth and a bright marker to show the grown-up helper",
        "result": "the roof edge is fixed and the books stay dry",
        "lesson": "asking for help is a smart part of solving problems",
        "tags": ["owl", "rain", "roof", "books"]
    },
    {
        "title": "Bruno and the Forest Swap Shop",
        "outline": "Forest friends have toys they no longer use. Bruno helps organize a friendly swap table so everyone can choose something new and make sure each trade is fair.",
        "friend": "a cheerful young hedgehog", "setting": "a sunny clearing with a wooden table",
        "goal": "share toys through a friendly swap",
        "problem": "everyone is unsure how to make fair trades",
        "clue": "a simple rule that each friend chooses one item at a time",
        "tool": "a turn-taking list and a swap table",
        "result": "each friend finds a toy they are happy to use",
        "lesson": "sharing works best when everyone gets a fair turn",
        "tags": ["swap shop", "hedgehog", "toys", "fairness"]
    },
    {
        "title": "Bruno's Autumn Color Hunt",
        "outline": "A young deer wants to make an autumn color chart. Bruno helps notice different colors in fallen leaves without picking anything from the trees.",
        "friend": "a young deer", "setting": "an autumn woodland path",
        "goal": "make a chart of autumn colors",
        "problem": "the leaves look like many similar shades at first",
        "clue": "one golden leaf, one red leaf, and one deep brown leaf on the path",
        "tool": "a color chart and fallen leaves",
        "result": "the deer completes a beautiful autumn color chart",
        "lesson": "noticing small differences makes exploring exciting",
        "tags": ["autumn", "deer", "color chart", "fallen leaves"]
    },
    {
        "title": "Bruno and the Little Tent",
        "outline": "A rabbit wants a cozy pretend camping spot for a story afternoon. Bruno helps make a tiny indoor tent with a blanket and cushions in the treehouse.",
        "friend": "a playful young rabbit", "setting": "the treehouse on a rainy afternoon",
        "goal": "make a cozy pretend camping tent",
        "problem": "the blanket keeps sliding off the chairs",
        "clue": "two sturdy cushions can hold the blanket edges",
        "tool": "a blanket, soft cushions, and a low table",
        "result": "the friends have a cozy little place for their story",
        "lesson": "simple ideas can create wonderful fun",
        "tags": ["tent", "rabbit", "blanket", "camping"]
    },
    {
        "title": "Bruno and the Garden Gate",
        "outline": "A beaver finds the garden gate does not close properly, so the little watering cans keep rolling away. Bruno helps notice a pebble caught beneath the gate and asks the garden keeper for help.",
        "friend": "a young beaver", "setting": "a small community garden",
        "goal": "keep the garden gate closed",
        "problem": "a small gap lets the gate swing open",
        "clue": "a round pebble caught below the gate",
        "tool": "a careful look and help from the garden keeper",
        "result": "the gate closes properly and the watering cans stay in place",
        "lesson": "small details can explain a big problem",
        "tags": ["beaver", "garden gate", "pebble", "keeper"]
    },
    {
        "title": "Bruno's Little Lighthouse",
        "outline": "An otter wants to guide toy boats around a pretend harbor in a shallow garden tray. Bruno helps make a tiny lighthouse from a paper cup and a bright paper top.",
        "friend": "a playful river otter", "setting": "a pretend harbor beside the treehouse",
        "goal": "make a lighthouse for toy boats",
        "problem": "the toy boats cannot tell where the harbor turn begins",
        "clue": "a tall paper cup can be seen from across the tray",
        "tool": "a paper cup, colored paper, and a simple marker",
        "result": "the toy boats follow the little lighthouse around the harbor",
        "lesson": "clear signs help everyone find their way",
        "tags": ["otter", "lighthouse", "toy boats", "harbor"]
    },
    {
        "title": "Bruno and the Tiny Windmill",
        "outline": "A mouse wants to see how a paper windmill turns. Bruno helps find a gentle breeze and compare how the windmill moves in sheltered and open places.",
        "friend": "a curious young mouse", "setting": "a sunny meadow beside the trees",
        "goal": "make a paper windmill spin",
        "problem": "the windmill stays still in a sheltered spot",
        "clue": "the tall grass sways in the open meadow",
        "tool": "a paper windmill and a gentle breeze",
        "result": "the paper blades spin round and round",
        "lesson": "trying a different place can help us discover how things work",
        "tags": ["windmill", "mouse", "breeze", "paper"]
    },
    {
        "title": "Bruno's Forgotten Picnic Blanket",
        "outline": "A squirrel arrives at the picnic clearing but cannot remember where the blanket was left. Bruno helps retrace the route using familiar landmarks and a careful search.",
        "friend": "a forgetful young squirrel", "setting": "a sunny picnic clearing",
        "goal": "find the picnic blanket before lunch",
        "problem": "the blanket is not where the squirrel expected",
        "clue": "a familiar stump beside the path",
        "tool": "a calm step-by-step search from one landmark to the next",
        "result": "the friends find the folded blanket beside the stump",
        "lesson": "staying calm helps us remember what to do",
        "tags": ["squirrel", "picnic blanket", "stump", "search"]
    },
    {
        "title": "Bruno and the Seed Sorting Day",
        "outline": "A mouse has a collection of garden seeds for spring and wants to keep them in order. Bruno helps sort the packets by picture and size.",
        "friend": "a careful field mouse", "setting": "a sunny potting table",
        "goal": "sort seed packets for the garden",
        "problem": "the packets have been mixed together",
        "clue": "the simple pictures printed on each packet",
        "tool": "small labeled baskets and a sorting chart",
        "result": "every seed packet has its own place",
        "lesson": "organizing things makes future jobs easier",
        "tags": ["mouse", "seeds", "sorting", "packets"]
    },
    {
        "title": "Bruno and the Missing Button",
        "outline": "A hedgehog is preparing a special vest for a forest celebration but notices one button is missing. Bruno helps look carefully around the sewing basket and finds it beside a spool.",
        "friend": "a young hedgehog", "setting": "a cozy craft room",
        "goal": "finish a vest for the forest celebration",
        "problem": "one small button has gone missing",
        "clue": "a tiny thread loop beside the sewing basket",
        "tool": "a careful search around the craft table",
        "result": "the button is found and the vest is ready for the celebration",
        "lesson": "patience helps us find little things",
        "tags": ["hedgehog", "button", "vest", "craft"]
    },
    {
        "title": "Bruno's Little Observatory",
        "outline": "An owl wants to watch the moon through a simple cardboard viewing tube. Bruno helps make a safe pretend telescope and draw the shapes they notice in the night sky.",
        "friend": "a curious young owl", "setting": "a quiet hilltop after sunset",
        "goal": "make a simple pretend telescope",
        "problem": "the owl cannot find a comfortable way to look at the moon",
        "clue": "a cardboard tube from the craft shelf",
        "tool": "a cardboard tube and a sky drawing sheet",
        "result": "the owl draws a lovely moon picture",
        "lesson": "curiosity grows when we explore together",
        "tags": ["owl", "observatory", "moon", "telescope"]
    },
    {
        "title": "Bruno and the Woven Basket",
        "outline": "A rabbit wants to carry soft moss for a craft project, but the little basket has a loose weave. Bruno helps ask the basket maker to show a simple repair and then tests it with light leaves.",
        "friend": "a young rabbit", "setting": "a craft table near the garden",
        "goal": "carry soft moss in a small basket",
        "problem": "the basket has a loose gap in its weave",
        "clue": "one strand has slipped out of place",
        "tool": "help from the basket maker and a light test with leaves",
        "result": "the basket holds the moss safely",
        "lesson": "learning from someone experienced is helpful",
        "tags": ["rabbit", "basket", "weaving", "craft"]
    },
    {
        "title": "Bruno's Story Postcard",
        "outline": "A young bird wants to send a postcard about a happy day in the forest. Bruno helps choose three little drawings that tell the story clearly.",
        "friend": "a young bluebird", "setting": "a sunny treehouse desk",
        "goal": "make a postcard for a cousin",
        "problem": "the bird has too many ideas to fit on one card",
        "clue": "three moments that made the day special",
        "tool": "three simple drawings and a short friendly message",
        "result": "the postcard tells a lovely little story",
        "lesson": "a few thoughtful details can say a lot",
        "tags": ["bluebird", "postcard", "drawing", "message"]
    },
    {
        "title": "Bruno and the Garden Maze",
        "outline": "A young tortoise wants to create a simple garden maze using fallen twigs and stones. Bruno helps make a clear path with a wide opening so every friend can find the way out.",
        "friend": "a patient young tortoise", "setting": "a wide patch of soft garden soil",
        "goal": "make a tiny garden maze",
        "problem": "the first path has a confusing dead end",
        "clue": "a broad opening can make the route easier to follow",
        "tool": "fallen twigs and smooth stones",
        "result": "all the friends find their way through the little maze",
        "lesson": "good plans make activities fun for everyone",
        "tags": ["tortoise", "maze", "twigs", "garden"]
    },
    {
        "title": "Bruno and the Gentle Snow Fort",
        "outline": "A fox wants a small snow fort for a pretend winter story. Bruno helps build a low, safe snow wall and leaves a wide doorway for everyone.",
        "friend": "a playful young fox", "setting": "a flat snowy clearing",
        "goal": "build a small pretend snow fort",
        "problem": "the snow wall keeps crumbling at the corners",
        "clue": "soft packed snow holds together better in small blocks",
        "tool": "small snow blocks and a wide doorway",
        "result": "the friends have a little fort for their winter game",
        "lesson": "working slowly together makes a stronger result",
        "tags": ["fox", "snow fort", "winter", "blocks"]
    },
    {
        "title": "Bruno and the Busy Ant",
        "outline": "An ant has a long list of tiny jobs before a picnic. Bruno helps sort them into a simple order and asks the other forest friends to help with one job each.",
        "friend": "a busy little ant", "setting": "a sunny picnic clearing",
        "goal": "get ready for a forest picnic",
        "problem": "too many little tasks feel hard to remember",
        "clue": "some jobs can happen at the same time",
        "tool": "a short list and friendly helpers",
        "result": "the picnic is ready and everyone has time to enjoy it",
        "lesson": "sharing tasks makes a big job feel smaller",
        "tags": ["ant", "picnic", "task list", "teamwork"]
    }

]

STOPWORDS = set("""
bruno the and a an to of in on at with for is was were be it its his her they
them their he she we you i as by from that this then when where what who how
but so very little one friend friends forest said looked look helped help found
new day morning kind kindness smiled smile
""".split())


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def next_episode_number(stories_dir):
    numbers = []
    for path in stories_dir.glob("episode_*.json"):
        match = re.fullmatch(r"episode_(\d{3,})", path.stem)
        if match:
            numbers.append(int(match.group(1)))
    return max(numbers, default=0) + 1


def read_history(stories_dir):
    history = []
    for path in sorted(stories_dir.glob("episode_*.json")):
        try:
            episode = load_json(path)
        except (OSError, json.JSONDecodeError):
            continue
        scenes = episode.get("scenes", [])
        plot = " ".join(
            "{} {} {}".format(
                scene.get("title", ""),
                scene.get("narration", ""),
                " ".join(line.get("text", "") for line in scene.get("dialogue", []) if isinstance(line, dict))
            )
            for scene in scenes
        )
        history.append({
            "episode": path.stem,
            "title": str(episode.get("title", "")),
            "moral": str(episode.get("moral", "")),
            "plot": plot[:1600]
        })
    return history


def content_words(text):
    return {
        word for word in re.findall(r"[a-z']{3,}", str(text).lower())
        if word not in STOPWORDS
    }


def jaccard(text_a, text_b):
    words_a, words_b = content_words(text_a), content_words(text_b)
    if not words_a or not words_b:
        return 0.0
    return len(words_a & words_b) / len(words_a | words_b)


def select_plan(episode_number, history):
    used_titles = {item["title"].strip().casefold() for item in history if item["title"].strip()}
    history_words = content_words(" ".join(item["title"] + " " + item["plot"] for item in history))
    start = (episode_number - 8) % len(PLANS)
    for offset in range(len(PLANS)):
        plan = PLANS[(start + offset) % len(PLANS)]
        if plan["title"].casefold() in used_titles:
            continue
        overlap = sum(1 for tag in plan["tags"] if content_words(tag) & history_words)
        if overlap >= 3:
            continue
        return plan
    raise RuntimeError("The story plan bank is exhausted. Add new original story plans.")


def extract_json(output):
    start = output.find("{")
    if start < 0:
        raise ValueError("No JSON object in model response")
    depth, in_string, escaped = 0, False, False
    for index in range(start, len(output)):
        char = output[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return json.loads(output[start:index + 1])
    raise ValueError("Incomplete JSON object returned by Qwen3")


def build_prompt(character, history, episode_number, plan, retry_note=""):
    identity = character.get("visual_identity", {}).get("description", BRUNO_ANCHOR)
    previous = [
        {"episode": item["episode"], "title": item["title"], "moral": item["moral"], "plot": item["plot"][:450]}
        for item in history
    ]
    return f"""/no_think
You are the lead writer of Bruno Tales, an original English-language storybook cartoon for children aged 3–7.

Create episode {episode_number:03d}. Use this exact, distinctive story plan. Do not replace it with a generic forest mystery.
EXACT TITLE: {plan['title']}
STORY PREMISE: {plan['outline']}
REQUIRED ELEMENTS: {', '.join(plan['tags'])}

BRUNO'S CANONICAL DESIGN:
{identity}
Every visual_prompt must explicitly include:
{BRUNO_ANCHOR}

Write natural, simple American English for a warm male storybook narrator. Use short sentences, gentle humor, kindness, and a positive ending. Avoid danger, violence, bullying, cruelty, or unsafe instructions. Use original characters only.

Return ONLY valid JSON, with no Markdown or commentary.
Required top-level keys: "title", "themes", "moral", "scenes".
The title must be exactly "{plan['title']}".
There must be exactly five scenes. Every scene requires: "id", "title", "duration_seconds", "visual_prompt", "narration", "dialogue".
Use ids scene_01 through scene_05; duration_seconds is 10.
Narration: exactly one clear, complete sentence of 12–17 spoken words per scene. Avoid long compound sentences. Dialogue: an array of objects with "speaker" and "text"; at most one very short dialogue line in the entire episode.
Total spoken words across narration and dialogue: 65–85.
Each scene must advance the specified premise. Do not reuse the events, problem, solution, characters, or discovery in previous episodes.

PREVIOUS EPISODES — avoid their plots and titles:
{json.dumps(previous, ensure_ascii=False, indent=2)}

{retry_note}
"""


def make_fallback(episode_id, plan, character):
    identity = character.get("visual_identity", {}).get("description", BRUNO_ANCHOR)
    friend = plan["friend"]
    narrations = [
        f"Bruno met {friend} beside {plan['setting']}.",
        f"{friend.capitalize()} hoped to {plan['goal']}, but {plan['problem']}.",
        f"Bruno spotted {plan['clue']} and thought of a plan.",
        f"Together, they used {plan['tool']} and took turns.",
        f"Soon, {plan['result']}. They learned that {plan['lesson']}."
    ]
    scenes = []
    scene_titles = [
        "A Forest Meeting", "A Little Challenge", "Bruno Notices Something",
        "A Plan Made Together", "A Happy Ending"
    ]
    actions = [
        f"Bruno greets {friend} beside {plan['setting']}; warm forest morning.",
        f"{friend.capitalize()} explains the small problem to Bruno; both look thoughtful and calm.",
        f"Bruno notices {plan['clue']}; clear, child-friendly view of the discovery.",
        f"Bruno and {friend} use {plan['tool']}; show gentle teamwork and safe actions.",
        f"Bruno and {friend} celebrate: {plan['result']}; cheerful forest ending."
    ]
    for index in range(5):
        scenes.append({
            "id": f"scene_{index + 1:02d}",
            "title": scene_titles[index],
            "duration_seconds": 10,
            "visual_prompt": f"{BRUNO_ANCHOR} {identity} {actions[index]} Polished 3D storybook scene, warm natural lighting, no text in image.",
            "narration": narrations[index],
            "dialogue": []
        })
    spoken = " ".join(scene["narration"] for scene in scenes)
    count = len(spoken.split())
    if count > 85:
        scenes[0]["narration"] = f"Bruno met {friend} one morning."
        count = len(" ".join(scene["narration"] for scene in scenes).split())
    if count < 65:
        scenes[-1]["narration"] += " It was a lovely day."
        count = len(" ".join(scene["narration"] for scene in scenes).split())
    if not 65 <= count <= 85:
        raise RuntimeError(f"Fallback voiceover must be 65–85 words; got {count}")
    return {
        "episode_id": episode_id,
        "series": "Bruno Tales",
        "title": plan["title"],
        "language": "en-US",
        "target_age": "3–7",
        "themes": ["kindness", "teamwork", "curiosity"],
        "moral": plan["lesson"],
        "formats": {
            "short": {"enabled": True, "target_seconds": 55, "aspect_ratio": "9:16"},
            "long": {"enabled": False, "target_seconds": 300, "aspect_ratio": "16:9"}
        },
        "scenes": scenes,
        "assets": {scene["id"]: scene["id"] + ".png" for scene in scenes}
    }


def compact_words(text, max_words):
    """Keep a readable short narration beat within a spoken-word budget."""
    text = " ".join(str(text).split())
    words = text.split()
    if len(words) <= max_words:
        return text
    shortened = " ".join(words[:max_words]).rstrip(",;:-")
    return shortened + "."


def validate_model_story(raw, episode_id, plan, history, character):
    if not isinstance(raw, dict):
        raise ValueError("Model output is not a JSON object")
    if str(raw.get("title", "")).strip().casefold() != plan["title"].casefold():
        raise ValueError(f'Title must be exactly "{plan["title"]}"')
    if not isinstance(raw.get("themes"), list) or not raw.get("moral"):
        raise ValueError("Themes and moral are required")
    if not isinstance(raw.get("scenes"), list) or len(raw["scenes"]) != 5:
        raise ValueError("Exactly five scenes are required")

    identity = character.get("visual_identity", {}).get("description", BRUNO_ANCHOR)
    scenes = []
    for index, scene in enumerate(raw["scenes"], start=1):
        for field in ("title", "visual_prompt", "narration", "dialogue"):
            if field not in scene:
                raise ValueError(f"Scene {index} is missing {field}")
        if not isinstance(scene["dialogue"], list):
            raise ValueError(f"Scene {index} dialogue must be a list")
        if not str(scene["narration"]).strip():
            raise ValueError(f"Scene {index} narration is empty")
        dialogue = [
            {"speaker": str(line.get("speaker", "Bruno")), "text": str(line.get("text", "")).strip()}
            for line in scene["dialogue"][:1]
            if isinstance(line, dict) and str(line.get("text", "")).strip()
        ]
        scenes.append({
            "id": f"scene_{index:02d}",
            "title": str(scene["title"]).strip(),
            "duration_seconds": 10,
            "visual_prompt": f"{BRUNO_ANCHOR} {identity} {str(scene['visual_prompt']).strip()}",
            "narration": compact_words(scene["narration"], 17),
            "dialogue": dialogue
        })

    # Five concise narration beats make a clean 30–45 second Short. Keep at most
    # one tiny spoken dialogue line so the total never exceeds the word budget.
    narration_words = sum(len(scene["narration"].split()) for scene in scenes)
    dialogue_budget = max(0, 85 - narration_words)
    dialogue_kept = False
    for scene in scenes:
        if not dialogue_kept and scene["dialogue"] and dialogue_budget >= 2:
            line = scene["dialogue"][0]
            line["text"] = compact_words(line["text"], min(4, dialogue_budget))
            if line["text"]:
                dialogue_budget -= len(line["text"].split())
                dialogue_kept = True
        else:
            scene["dialogue"] = []

    spoken = " ".join(
        scene["narration"] + " " + " ".join(line["text"] for line in scene["dialogue"])
        for scene in scenes
    )
    count = len(spoken.split())
    if not 65 <= count <= 85:
        raise ValueError(f"Voiceover must be 65–85 words; model produced {count}")

    generated_plot = plan["title"] + " " + str(raw["moral"]) + " " + " ".join(
        scene["title"] + " " + scene["narration"] + " " + " ".join(line["text"] for line in scene["dialogue"])
        for scene in scenes
    )
    for previous in history:
        previous_plot = previous["title"] + " " + previous["moral"] + " " + previous["plot"]
        if jaccard(generated_plot, previous_plot) >= 0.38:
            raise ValueError(f"Story resembles previous episode {previous['episode']}")

    return {
        "episode_id": episode_id,
        "series": "Bruno Tales",
        "title": plan["title"],
        "language": "en-US",
        "target_age": "3–7",
        "themes": raw["themes"],
        "moral": str(raw["moral"]),
        "formats": {
            "short": {"enabled": True, "target_seconds": 55, "aspect_ratio": "9:16"},
            "long": {"enabled": False, "target_seconds": 300, "aspect_ratio": "16:9"}
        },
        "scenes": scenes,
        "assets": {scene["id"]: scene["id"] + ".png" for scene in scenes}
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stories-dir", default="stories")
    parser.add_argument("--character", default="characters/bruno.json")
    parser.add_argument("--llama", default="llama")
    parser.add_argument("--model", default=MODEL_DEFAULT)
    parser.add_argument("--timeout", type=int, default=1200)
    args = parser.parse_args()

    stories_dir = Path(args.stories_dir)
    stories_dir.mkdir(parents=True, exist_ok=True)
    character = load_json(Path(args.character))
    episode_number = next_episode_number(stories_dir)
    episode_id = f"episode_{episode_number:03d}"
    target = stories_dir / f"{episode_id}.json"
    if target.exists():
        print(f"ERROR: Refusing to overwrite {target}", file=sys.stderr)
        return 2

    history = read_history(stories_dir)
    plan = select_plan(episode_number, history)
    episode = None
    rejection = ""
    for attempt in range(1, 3):
        prompt = build_prompt(character, history, episode_number, plan, rejection)
        command = [
            args.llama, "cli", "-hf", args.model,
            "--single-turn", "--no-display-prompt", "--jinja",
            "--temp", str(0.65 if attempt == 1 else 0.78),
            "--top-p", "0.85", "--top-k", "30",
            "--presence-penalty", "1.5",
            "-c", "8192", "-n", "1200", "-t", "4", "-p", prompt
        ]
        print(f"Qwen3 generation attempt {attempt}/2: {plan['title']}", flush=True)
        try:
            completed = subprocess.run(
                command, check=False, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=args.timeout
            )
            if completed.returncode != 0:
                raise RuntimeError((completed.stderr or "llama.cpp failed")[-2500:])
            raw = extract_json(completed.stdout)
            episode = validate_model_story(raw, episode_id, plan, history, character)
            print("Qwen3 story passed title, duplicate, scene, and length validation.", flush=True)
            break
        except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError, RuntimeError) as exc:
            rejection = f"Your previous output was rejected: {exc}. Correct the issue and return only the required JSON, following the exact title and story premise."
            print(f"WARNING: attempt {attempt} rejected: {exc}", file=sys.stderr)

    if episode is None:
        print("Qwen3 did not produce a valid story. Using the curated unique fallback for this episode.", file=sys.stderr)
        episode = make_fallback(episode_id, plan, character)

    target.write_text(json.dumps(episode, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {episode_id}: {episode['title']}")
    print(f"STORY_FILE={target.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
