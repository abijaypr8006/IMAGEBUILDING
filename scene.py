"""Weakly supervised scene matching for optional cinematography cues."""
import json
from functools import lru_cache
from pathlib import Path
import re

MODEL = Path(__file__).with_name('scene_model.json')
PHOTO_MODEL = Path(__file__).with_name('photo_model.json')
PHOTO_TOPICS = {
    'portrait': ('portrait face model eyes lips smile hair people woman man person',
                 'Check pupil alignment, skin texture, natural expression, hands and catchlight direction.'),
    'architecture': ('architecture building skyscraper house street city bridge church interior tower room urban',
                     'Check parallel verticals, vanishing points, window spacing and structural continuity.'),
    'wildlife': ('animal wildlife mammal bird insect dog cat horse fish butterfly reptile',
                 'Check species markings, anatomy, limb count, eyes and realistic fur, wing or scale detail.'),
    'flora': ('plant flower botanical garden petal leaves blossom bloom foliage rose floral',
              'Check branching structure, petal edges, natural variation and separation from the background.'),
    'water': ('water sea ocean river lake wet beach waves pond swimming coast',
              'Check horizon, reflection alignment, refraction and interaction with the waterline.'),
    'landscape': ('landscape nature mountain forest sunrise sunset outdoors sky field scenery valley',
                  'Check horizon, atmospheric depth, terrain scale and continuity of directional light.'),
    'food': ('food drink meal dessert fruit vegetable coffee bread cake lunch dinner',
             'Check material texture, plausible portions, edges of dishes, crumbs and specular highlights.'),
    'graphic': ('graphic illustration vector cartoon icon silhouette logo typography symbol pattern drawing',
                'Check silhouette clarity, tangencies, edge quality, line weight and unintended lettering.'),
    'product': ('object isolated product jewelry watch bottle glass cosmetics perfume studio',
                'Check material finish, contact shadow, label accuracy, product geometry and edge separation.'),
    'vehicle': ('car truck plane airplane bicycle motorcycle boat vehicle transport train',
                'Check wheel alignment, reflections, scale, perspective and mechanical connections.'),
}
TOPICS = {
    'liquid': ('river lake ocean sea beach waves swimming pool fountain waterfall pond rain seawater water ripples splash pouring coffee espresso pour surfer',
               'Respect gravity, surface tension, spray trajectories, drag and diminishing ripples.'),
    'transport': ('cars car road street vehicle vehicles traffic truck bus train bicycle motorcycle driving drive coupe taxi highway',
                  'Track tire contact and rotation, inertia, suspension loading and road-relative parallax.'),
    'foliage': ('leaves leaf trees bushes foliage branches forest grass meadow garden vegetation flowers',
                'Match wind direction, flexible stems, delayed leaf motion and shifting dappled light.'),
    'interior': ('kitchen bedroom bathroom hallway apartment sofa ceiling cabinets furniture dining countertop staircase',
                 'Keep verticals, floor contacts, scale, doorways and shadow geometry consistent.'),
    'fabric': ('cloth fabric curtains curtain shirt flag dress jacket skirt blanket scarf textile',
               'Show tension at anchors, folds under gravity and damped fabric follow-through.'),
    'human': ('walking running jogging dancing runner woman man child rider athlete cyclist dancer',
              'Maintain anatomy, balance, weight transfer and planted feet without sliding.'),
    'reflection': ('mirror mirrored glass mirrors reflective reflections windows shiny metallic',
                   'Change specular highlights and reflections with viewpoint while keeping light sources fixed.'),
    'atmosphere': ('mist smoke clouds fog foggy steam flames fire snow dust haze',
                   'Relate buoyancy, turbulence, settling and wind shear to scale and light scattering.'),
    'animals': ('dog dogs cat cats bird birds horse horses wildlife animal animals',
                'Use species-specific joint limits, gait, body weight, ground contact and natural secondary motion.'),
}
ANCHORS = {name:set(words.split()) for name,(words,_) in TOPICS.items()}
PHOTO_ANCHORS = {name:set(words.split()) for name,(words,_) in PHOTO_TOPICS.items()}


def tokens(text):
    return set(re.findall('[a-z]{3,}',text.lower()))


@lru_cache
def weights(path):
    return json.loads(path.read_text(encoding='utf8'))['weights']


def suggest(text, model=None, photo=False):
    model = weights(PHOTO_MODEL if photo else MODEL) if model is None else model
    anchors = PHOTO_ANCHORS if photo else ANCHORS
    terms = tokens(text)
    ranks = {}
    for tag in anchors:
        values = sorted((model[tag].get(w,0) for w in terms), reverse=True)
        score = sum(values[:3])
        if terms & anchors[tag]:
            score += 10
        if score >= 2.2:
            ranks[tag] = score
    return sorted(ranks, key=ranks.get, reverse=True)[:2]
