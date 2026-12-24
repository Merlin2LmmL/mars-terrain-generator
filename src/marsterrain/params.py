"""All settings of a terrain. Lengths of natural features are in metres on Mars, rover values in model metres."""
from dataclasses import asdict, dataclass, fields, replace

from .sources import ASSUMPTION, SOURCES


@dataclass(frozen=True)
class Field:
    group: str
    lo: float
    hi: float
    step: float
    unit: str
    de: str
    en: str
    help_de: str
    help_en: str
    source: str = ASSUMPTION


FIELDS = {
    "size": Field("main", 3, 200, 1, "m", "Größe", "Size", "Kantenlänge des Geländes im Modell.", "Edge length of the model terrain."),
    "rocks": Field("main", 0, 0.30, 0.01, "", "Steine", "Rocks", "Anteil der Fläche unter Steinen und Felskanten (k*).", "Area share covered by rocks and rock edges (k*).", "ruesch2021"),
    "relief": Field("main", 0, 3, 0.05, "×", "Relief", "Relief", "1 = Höhenunterschiede wie im echten Vorbild.", "1 = height differences as in the real reference.", "hirise"),
    "sand": Field("main", 0, 0.9, 0.05, "", "Sand", "Sand", "Anteil der Fläche mit Sandbedeckung.", "Share of the area covered by sand.", "swan2021"),
    "hazards": Field("main", 0, 1, 0.05, "", "Gefahren", "Hazards", "Höhe und Häufigkeit von Felsstufen und weichem Sand.", "Height and frequency of ledges and soft sand."),

    "rock_min": Field("rocks", 0.1, 1, 0.05, "m", "Kleinster Stein", "Smallest rock", "Kleinere Steine werden nur als Farbe dargestellt.", "Smaller rocks are only shown as colour."),
    "rock_max": Field("rocks", 0.5, 6, 0.1, "m", "Größter Stein", "Largest rock", "Obergrenze der Größenverteilung.", "Upper end of the size distribution.", "golombek1997"),
    "angular": Field("rocks", 0, 1, 0.05, "", "Kantigkeit", "Angularity", "0 = gerundet, 1 = scharfkantig.", "0 = rounded, 1 = sharp-edged.", "golombek_shape"),
    "burial": Field("rocks", 0, 0.8, 0.05, "", "Vergrabung", "Burial", "Mittlerer Anteil der Steinhöhe unter der Oberfläche.", "Mean share of the rock height below ground.", "golombek_shape"),
    "clustering": Field("rocks", 0, 1, 0.05, "", "Häufung", "Clustering", "Wie stark sich Steine an Stufen und Kraterrändern sammeln.", "How strongly rocks gather at ledges and crater rims.", "golombek2021"),

    "craters": Field("craters", 0, 20, 0.5, "/ha", "Krater", "Craters", "Krater über 5 m Durchmesser je Hektar auf dem Mars.", "Craters above 5 m diameter per hectare on Mars.", "golombek2020"),
    "big_crater": Field("craters", 0, 200, 5, "m", "Großer Krater", "Large crater", "Durchmesser eines zusätzlichen Kraters, dessen Rand durchs Gelände läuft. 0 = keiner.", "Diameter of one extra crater whose rim crosses the terrain. 0 = none."),
    "crater_wear": Field("craters", 0, 1, 0.05, "", "Verwitterung", "Degradation", "0 = frisch (Tiefe 0,2 × Durchmesser), 1 = fast eingeebnet.", "0 = fresh (depth 0.2 × diameter), 1 = almost levelled.", "warner2020"),

    "wind": Field("sand", 0, 360, 5, "°", "Windrichtung", "Wind direction", "Richtung, in die der Wind weht.", "Direction the wind blows towards.", "martin2026"),
    "ripple_length": Field("sand", 0.8, 15, 0.1, "m", "Rippelabstand", "Ripple spacing", "Abstand der Kämme. Zwischen 0,2 und 0,8 m gibt es auf dem Mars keine.", "Crest spacing. None exist on Mars between 0.2 and 0.8 m.", "lapotre2018"),
    "ripple_height": Field("sand", 0, 0.15, 0.005, "", "Rippelhöhe", "Ripple height", "Höhe geteilt durch Abstand.", "Height divided by spacing.", "kozakiewicz2024"),
    "soft": Field("sand", 0, 1, 0.05, "", "Weicher Sand", "Soft sand", "Anteil des Sands, auf dem Räder rutschen.", "Share of the sand on which wheels slip.", "arvidson2017"),

    "bedrock": Field("bedrock", 0, 0.8, 0.05, "", "Freier Fels", "Exposed bedrock", "Anteil der sandfreien Fläche mit Felsplatten.", "Share of the sand-free area with rock slabs.", "swan2021"),
    "slab_size": Field("bedrock", 0.4, 4, 0.1, "m", "Plattengröße", "Slab size", "Mittlerer Abstand der Risse.", "Mean spacing of the cracks.", "jhoti2024"),
    "ledge": Field("bedrock", 0, 4, 0.1, "m", "Stufenhöhe", "Ledge height", "Höhe der Felsschichten auf dem Mars.", "Thickness of the rock layers on Mars.", "stack2010"),

    "friction": Field("friction", 0.1, 1.5, 0.01, "", "Fester Boden, Fels", "Firm ground, rock", "Reibungszahl zwischen Rad und Regolith, Fels und Steinen.", "Coefficient of friction between wheel and regolith, bedrock and rocks.", "sullivan2011"),
    "friction_soft": Field("friction", 0.05, 1.5, 0.01, "", "Weicher Sand", "Soft sand", "Reibungszahl zwischen Rad und weichem Sand.", "Coefficient of friction between wheel and soft sand.", "heverly2013"),

    "scale": Field("grid", 1, 10, 0.5, "", "Maßstab 1 :", "Scale 1 :", "5 passt die Räder von Perseverance (52,5 cm) an 11,2 cm an.", "5 matches Perseverance's wheels (52.5 cm) to 11.2 cm.", "nasa_wheels"),
    "res": Field("grid", 0.01, 0.1, 0.005, "m", "Rasterweite", "Grid spacing", "Abstand der Höhenpunkte im Modell.", "Spacing of height points in the model."),

    "step_limit": Field("rover", 0.01, 0.5, 0.005, "m", "Höchste Stufe", "Highest step", "Höhere Stufen gelten als unpassierbar.", "Higher steps count as impassable.", "jpl_autonav"),
    "slope_limit": Field("rover", 5, 45, 1, "°", "Größte Neigung", "Steepest slope", "Steilere Hänge gelten als unpassierbar.", "Steeper slopes count as impassable.", "maimone2026"),
    "rover_width": Field("rover", 0.1, 3, 0.01, "m", "Breite", "Width", "Breite über die Räder.", "Width across the wheels."),
    "rover_length": Field("rover", 0.1, 3, 0.01, "m", "Länge", "Length", "Länge über die Räder.", "Length across the wheels."),
    "wheel": Field("rover", 0.02, 0.6, 0.002, "m", "Raddurchmesser", "Wheel diameter", "Bestimmt, auf welcher Strecke eine Stufe zählt.", "Sets the distance over which a step counts."),

    "distance": Field("task", 0.3, 0.95, 0.05, "×", "Abstand Start–Ziel", "Start–goal distance", "Luftlinie geteilt durch die Geländegröße.", "Straight line divided by the terrain size."),
    "detour_min": Field("task", 1, 2, 0.01, "×", "Kleinster Umweg", "Smallest detour", "Sicherer Weg geteilt durch Luftlinie, mindestens.", "Safe path divided by straight line, at least."),
    "detour_max": Field("task", 1.05, 5, 0.05, "×", "Größter Umweg", "Largest detour", "Sicherer Weg geteilt durch Luftlinie, höchstens.", "Safe path divided by straight line, at most."),
}
GROUPS = {
    "main": ("Gelände", "Terrain"), "rocks": ("Steine", "Rocks"), "craters": ("Krater", "Craters"),
    "sand": ("Sand", "Sand"), "bedrock": ("Fels", "Bedrock"), "friction": ("Reibung", "Friction"), "rover": ("Rover", "Rover"),
    "task": ("Aufgabe", "Task"), "grid": ("Maßstab und Raster", "Scale and grid"),
}
REGIONS = ("jezero", "gale")
MOST_CELLS = 4000
FARTHEST = 1e5
FROM_DATA = ("relief", "craters", "big_crater", "crater_wear", "ledge")     # come from the measurement at a real place


@dataclass(frozen=True)
class Settings:
    seed: int = 1
    place: str = ""             # real place: "<HiRISE model or global>,<longitude>,<latitude>", empty for a generated one
    region: str = "jezero"
    task: bool = False          # start, goal and a safe path between them
    start: str = ""             # own pose "x,y" or "x,y,degrees", metres in the model from the centre
    goal: str = ""
    east: float = 0             # where the centre lies on the surface, metres in the model from its origin
    north: float = 0
    variant: int = 0            # first variant of the seed that is tried
    size: float = 30
    rocks: float = 0.07
    relief: float = 1.0
    sand: float = 0.15
    hazards: float = 0.5
    rock_min: float = 0.1
    rock_max: float = 3.0
    angular: float = 0.55
    burial: float = 0.2
    clustering: float = 0.6
    craters: float = 7.0
    big_crater: float = 0
    crater_wear: float = 0.75
    wind: float = 340
    ripple_length: float = 2.6
    ripple_height: float = 0.065
    soft: float = 1.0
    bedrock: float = 0.5
    slab_size: float = 1.3
    ledge: float = 1.0
    friction: float = 0.6
    friction_soft: float = 0.31
    scale: float = 5
    res: float = 0.02
    step_limit: float = 0.07
    slope_limit: float = 20
    rover_width: float = 0.30
    rover_length: float = 0.40
    wheel: float = 0.112
    distance: float = 0.7
    detour_min: float = 1.05
    detour_max: float = 2.5

    def __post_init__(self):
        if self.region not in REGIONS:
            raise ValueError(f"region must be one of {', '.join(REGIONS)}, not {self.region!r}")
        if not isinstance(self.task, bool):
            raise ValueError("task must be true or false")
        if self.place:
            self.location()
        if not (abs(self.east) <= FARTHEST and abs(self.north) <= FARTHEST):
            raise ValueError(f"east and north must be between {-FARTHEST:g} and {FARTHEST:g}")
        for name in ("start", "goal"):
            p = self.pose(name)
            if p and max(abs(p[0]), abs(p[1])) > self.size / 2:
                raise ValueError(f"{name} lies outside the terrain")
        for key, f in FIELDS.items():
            value = getattr(self, key)
            if not f.lo <= value <= f.hi:
                raise ValueError(f"{key} must be between {f.lo} and {f.hi}, not {value}")
        if self.size / self.res > MOST_CELLS + 1e-6:
            raise ValueError(f"at most {MOST_CELLS} cells per side: a size of {self.size:g} m needs res of at least {self.size / MOST_CELLS:g}")
        if self.rock_min >= self.rock_max:
            raise ValueError("rock_min must be smaller than rock_max")
        if self.detour_min >= self.detour_max:
            raise ValueError("detour_min must be smaller than detour_max")

    @classmethod
    def preset(cls, name="mixed", **changes):
        return replace(cls(**PRESETS[name]["values"]), **changes)

    @classmethod
    def from_dict(cls, values):
        known = {f.name for f in fields(cls)}
        unknown = set(values) - known
        if unknown:
            raise ValueError(f"unknown settings: {', '.join(sorted(unknown))}")
        return cls(**values)

    def location(self):
        """HiRISE model or "global", longitude and latitude of the real place."""
        try:
            product, lon, lat = self.place.split(",")
            return product, float(lon), float(lat)
        except ValueError:
            raise ValueError("place must look like DTEEC_002387_1985_003798_1985_A01,77.45,18.44") from None

    def pose(self, name):
        """x, y and yaw in degrees (None if not given) of the start or the goal, None if it was not set."""
        text = getattr(self, name)
        if not text:
            return None
        try:
            x, y, *yaw = (float(v) for v in text.split(","))
            if len(yaw) > 1 or not all(abs(v) < 1e6 for v in (x, y, *yaw)):
                raise ValueError
        except ValueError:
            raise ValueError(f"{name} must look like 1.5,-3 or 1.5,-3,90") from None
        return x, y, yaw[0] if yaw else None

    @property
    def surface(self):
        """Only what shapes the ground, whatever part of it is cut out."""
        same = Settings.__dataclass_fields__
        return replace(self, task=False, start="", goal="", east=0, north=0, variant=0, friction=same["friction"].default, friction_soft=same["friction_soft"].default)

    @property
    def estimated(self):
        """Only the global elevation model is used, so just the slope is measured."""
        return self.place.startswith("global,")

    def as_dict(self):
        return asdict(self)


PRESETS = {
    "mixed": dict(de="Gemischt", en="Mixed", values={}),
    "plain": dict(de="Ebene", en="Plain", values=dict(rocks=0.03, relief=0.8, sand=0.1, hazards=0.25, bedrock=0.1, ledge=0.8)),
    "slabs": dict(de="Felsplatten", en="Rock slabs", values=dict(rocks=0.06, sand=0.1, hazards=0.6, bedrock=0.75, ledge=1.8)),
    "dunes": dict(de="Dünenfeld", en="Dune field", values=dict(rocks=0.03, sand=0.75, hazards=0.5, bedrock=0.15, ripple_length=6.0, craters=2)),
    "crater": dict(de="Kraterrand", en="Crater rim", values=dict(rocks=0.10, relief=1.3, sand=0.15, hazards=0.6, craters=14, big_crater=90, crater_wear=0.5)),
    "boulders": dict(de="Blockfeld", en="Boulder field", values=dict(rocks=0.19, sand=0.1, hazards=0.4, rock_max=4.0, clustering=0.8)),
}

assert all(f.source == ASSUMPTION or f.source in SOURCES for f in FIELDS.values())
