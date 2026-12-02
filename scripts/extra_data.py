"""Additional sample data for VrikshaDB: ~100 more Indian tree species with families, habitats, states, local names,
and MongoDB field observations / seasonal sightings. Used by scripts/build_extra_data.py.

Notes on reliability
- Names, families and the state lists come from general botanical references and are meant as a realistic SAMPLE, not a flora.
- IUCN statuses are NOT typed in here: they are looked up with scripts/verify_iucn.py (Wikidata, which mirrors the IUCN Red List)
  and cached in scripts/iucn_status_cache.json. A species that has no IUCN entry there is stored as NE (Not Evaluated).
- Heights are typical maximum heights; flowering seasons are approximate. Check against a flora before citing."""

# (family, order, description)
NEW_FAMILIES = [
    ("Arecaceae", "Arecales", "Palm family; coconut, areca and palmyra"),
    ("Annonaceae", "Magnoliales", "Custard apple family"),
    ("Apocynaceae", "Gentianales", "Dogbane family; many trees with milky latex"),
    ("Bignoniaceae", "Lamiales", "Trumpet-creeper family; showy-flowered trees"),
    ("Cannabaceae", "Rosales", "Hemp family; includes nettle trees"),
    ("Ulmaceae", "Rosales", "Elm family"),
    ("Casuarinaceae", "Fagales", "She-oak family; coastal nitrogen-fixing trees"),
    ("Fagaceae", "Fagales", "Oak and chestnut family"),
    ("Betulaceae", "Fagales", "Birch and alder family"),
    ("Juglandaceae", "Fagales", "Walnut family"),
    ("Rosaceae", "Rosales", "Rose family; includes wild cherries and pears"),
    ("Cupressaceae", "Cupressales", "Cypress family; Himalayan conifers"),
    ("Clusiaceae", "Malpighiales", "Garcinia family; kokum and relatives"),
    ("Calophyllaceae", "Malpighiales", "Calophyllum and ironwood family"),
    ("Myristicaceae", "Magnoliales", "Nutmeg family; swamp forest trees"),
    ("Elaeocarpaceae", "Oxalidales", "Rudraksha family"),
    ("Magnoliaceae", "Magnoliales", "Magnolia and champak family"),
    ("Lauraceae", "Laurales", "Laurel family; cinnamon and camphor"),
    ("Lecythidaceae", "Ericales", "Brazil-nut family; includes Indian oak"),
    ("Rutaceae", "Sapindales", "Citrus family; includes bael"),
    ("Rubiaceae", "Gentianales", "Coffee family; kadam and haldu"),
    ("Sapotaceae", "Ericales", "Sapodilla family; mahua and bakul"),
    ("Ebenaceae", "Ericales", "Ebony family"),
    ("Phyllanthaceae", "Malpighiales", "Amla family"),
    ("Euphorbiaceae", "Malpighiales", "Spurge family"),
    ("Putranjivaceae", "Malpighiales", "Putranjiva family"),
    ("Salicaceae", "Malpighiales", "Willow and poplar family"),
    ("Sapindaceae", "Sapindales", "Soapberry family; includes maples and horse chestnut"),
    ("Oleaceae", "Lamiales", "Olive family; ash and night jasmine"),
    ("Lythraceae", "Myrtales", "Crape-myrtle family; includes Sonneratia mangroves"),
    ("Acanthaceae", "Lamiales", "Acanthus family; includes Avicennia mangroves"),
    ("Moringaceae", "Brassicales", "Drumstick family"),
    ("Simaroubaceae", "Sapindales", "Quassia family"),
    ("Rhamnaceae", "Rosales", "Buckthorn family; includes jujube"),
    ("Dilleniaceae", "Dilleniales", "Dillenia family"),
    ("Boraginaceae", "Boraginales", "Borage family; includes Cordia"),
    ("Loganiaceae", "Gentianales", "Strychnine family"),
    ("Cornaceae", "Cornales", "Dogwood family"),
    ("Salvadoraceae", "Brassicales", "Toothbrush tree family"),
    ("Symplocaceae", "Ericales", "Sweetleaf family; includes Lodhra"),
    ("Capparaceae", "Brassicales", "Caper family; includes Varuna"),
    ("Myricaceae", "Fagales", "Bayberry family; includes Himalayan box myrtle"),
    ("Platanaceae", "Proteales", "Plane tree family; the chinar of Kashmir"),
    ("Theaceae", "Ericales", "Tea family; includes the needlewood of the north-east"),
    ("Achariaceae", "Malpighiales", "Chaulmoogra family"),
    ("Zygophyllaceae", "Zygophyllales", "Caltrop family; includes the desert date"),
    ("Primulaceae", "Ericales", "Primrose family; includes the river mangrove"),
]

# (habitat_type, climate, elevation_range)
NEW_HABITATS = [
    ("Tropical Dry Evergreen Forest", "Hot, rainfall 800-1200 mm, NE monsoon", "0-100 m"),
    ("Alpine Scrub", "Very cold, snow-bound for months", "3300-4500 m"),
    ("Coastal Sand Dune and Beach Forest", "Warm, saline wind, sandy soil", "0-10 m"),
]

# (state_name, geographic_zone, biogeographic_zone)
NEW_REGIONS = [
    ("Telangana", "South", "Deccan Peninsula"),
    ("Chhattisgarh", "Central", "Deccan Peninsula"),
    ("Bihar", "East", "Gangetic Plain"),
    ("Uttar Pradesh", "North", "Gangetic Plain"),
    ("Punjab", "North", "Gangetic Plain"),
    ("Haryana", "North", "Semi-Arid"),
    ("Jammu and Kashmir", "North", "Himalaya"),
    ("Arunachal Pradesh", "North-East", "North-East"),
    ("Tripura", "North-East", "North-East"),
    ("Nagaland", "North-East", "North-East"),
    ("Manipur", "North-East", "North-East"),
    ("Mizoram", "North-East", "North-East"),
    ("Andaman and Nicobar Islands", "East", "Islands"),
    ("Delhi", "North", "Semi-Arid"),
]

# habitat ids: 1 wet evergreen, 2 semi-evergreen, 3 moist deciduous, 4 dry deciduous, 5 thorn, 6 mangrove, 7 subtropical pine,
# 8 Himalayan moist temperate, 9 Himalayan dry temperate, 10 subalpine, 11 shola, 12 subtropical broadleaved hill,
# 13 riparian, 14 Myristica swamp, 15 urban/avenue, 16 dry evergreen (new), 17 alpine scrub (new), 18 coastal sand/beach (new)

SPECIES = []
_BATCH = ("Compiled sample", "Compiled sample of well-known Indian trees; verify with a flora, e.g. Gamble, Flora of the Presidency "
                             "of Madras, or Brandis, Indian Trees (1906)")


def set_batch(group, reference):
    """All species added after this call belong to this source group until the next call."""
    global _BATCH
    _BATCH = (group, reference)


def sp(sci, common, family, height, leaf, season, endemic, importance, states, habitats, names="", intro=False):
    """states: 'State:C;State:O:I' (C common, O occasional, R rare; optional :I = introduced / :N = native override)."""
    SPECIES.append(dict(sci=sci, common=common, family=family, height=height, leaf=leaf, season=season, endemic=endemic,
                        importance=importance, states=states, habitats=[int(h) for h in habitats.split()],
                        names=[tuple(n.split("|")) for n in names.split(";") if n], intro=intro, src=_BATCH))


# Approximate climate of each forest type: (rain_min_mm, rain_max_mm, mean annual temperature min, max in deg C).
# Rainfall classes follow the Champion and Seth forest-type groups; temperatures are rounded class values. Approximate.
HABITAT_CLIMATE = {
    "Tropical Wet Evergreen Forest": (2500, 6000, 22, 28), "Tropical Semi-Evergreen Forest": (2000, 3000, 22, 28),
    "Tropical Moist Deciduous Forest": (1200, 2000, 22, 28), "Tropical Dry Deciduous Forest": (900, 1500, 22, 30),
    "Tropical Thorn Forest": (300, 700, 24, 30), "Littoral and Mangrove Swamp": (1000, 3500, 24, 30),
    "Subtropical Pine Forest": (1000, 2000, 14, 22), "Himalayan Moist Temperate Forest": (1000, 2500, 8, 16),
    "Himalayan Dry Temperate Forest": (300, 1000, 5, 14), "Subalpine Forest": (800, 2000, 0, 8),
    "Montane Wet Temperate (Shola) Forest": (1500, 3000, 10, 17), "Subtropical Broadleaved Hill Forest": (1200, 2500, 14, 22),
    "Riparian / Riverine Forest": (600, 3000, 15, 30), "Myristica Swamp": (3000, 6000, 22, 28),
    "Urban and Avenue Plantation": (400, 3000, 10, 30), "Tropical Dry Evergreen Forest": (800, 1300, 25, 30),
    "Alpine Scrub": (400, 1500, -5, 5), "Coastal Sand Dune and Beach Forest": (600, 3500, 24, 29),
}


# ---- Moraceae
sp("Ficus benghalensis", "Banyan", "Moraceae", 30, "Evergreen", "Mar-May", False,
   "National tree of India; keystone fig for birds and bats; sacred and shade tree",
   "Karnataka:C;Tamil Nadu:C;Maharashtra:C;Uttar Pradesh:C;Gujarat:C;West Bengal:O", "3 4 15",
   "Aala|Kannada;Bargad|Hindi;Aalamaram|Tamil;Marri|Telugu")
sp("Ficus religiosa", "Peepal", "Moraceae", 30, "Deciduous", "Year-round", False,
   "Sacred fig; fruit for birds; large shade tree", "Uttar Pradesh:C;Bihar:C;Karnataka:C;Maharashtra:C;Odisha:O;Delhi:C", "3 4 15",
   "Arali|Kannada;Peepal|Hindi;Arasu|Tamil")
sp("Ficus racemosa", "Cluster fig", "Moraceae", 25, "Evergreen", "Year-round", False,
   "Riverbank fig whose fruit feeds many animals; medicinal",
   "Karnataka:C;Kerala:C;Tamil Nadu:C;Madhya Pradesh:O;Assam:O", "13 3 2", "Atti|Kannada;Gular|Hindi;Athi|Malayalam")
sp("Artocarpus heterophyllus", "Jackfruit", "Moraceae", 20, "Evergreen", "Dec-Feb", False,
   "Large edible fruit; staple food tree and timber", "Kerala:C;Karnataka:C;Tamil Nadu:C;Goa:C;Odisha:O", "1 2 15",
   "Halasu|Kannada;Kathal|Hindi;Chakka|Malayalam;Panasa|Telugu")
sp("Artocarpus hirsutus", "Wild jack", "Moraceae", 40, "Evergreen", "Jan-Mar", True,
   "Western Ghats endemic; durable timber used for boats", "Kerala:O;Karnataka:O;Goa:R;Tamil Nadu:R;Maharashtra:R", "1 2",
   "Hebbalasu|Kannada;Anjili|Malayalam")
# ---- Combretaceae
sp("Terminalia arjuna", "Arjun", "Combretaceae", 30, "Deciduous", "Mar-Jun", False,
   "Riverside tree; bark used in traditional heart medicine", "Madhya Pradesh:C;Uttar Pradesh:C;Karnataka:O;Maharashtra:O;Bihar:O;Chhattisgarh:C", "13 3",
   "Holematti|Kannada;Arjun|Hindi;Neermaruthu|Tamil")
sp("Terminalia bellirica", "Bahera", "Combretaceae", 35, "Deciduous", "Apr-Jun", False,
   "One of the three fruits of triphala; large deciduous forest tree", "Karnataka:C;Maharashtra:C;Madhya Pradesh:C;Odisha:C;Kerala:O", "3 4 2",
   "Tare|Kannada;Bahera|Hindi")
sp("Terminalia chebula", "Haritaki", "Combretaceae", 30, "Deciduous", "Apr-Jun", False,
   "Medicinal fruit (triphala); dry and moist deciduous forest", "Karnataka:C;Uttarakhand:O;Himachal Pradesh:O;Odisha:C;Kerala:O;Telangana:O", "3 4",
   "Alale|Kannada;Harad|Hindi;Kadukkai|Tamil")
sp("Terminalia elliptica", "Asan", "Combretaceae", 30, "Deciduous", "Jun-Sep", False,
   "Fire-resistant crocodile bark; valuable timber", "Karnataka:C;Madhya Pradesh:C;Maharashtra:C;Odisha:C;Jharkhand:C;Chhattisgarh:C", "3 4",
   "Matti|Kannada;Saj|Hindi")
# ---- Arecaceae
sp("Cocos nucifera", "Coconut", "Arecaceae", 30, "Evergreen", "Year-round", False,
   "Coastal palm; food, oil and fibre; livelihood tree", "Kerala:C;Karnataka:C;Tamil Nadu:C;Goa:C;Andhra Pradesh:C;Odisha:O", "18 15",
   "Thengina mara|Kannada;Nariyal|Hindi;Thengu|Malayalam")
sp("Borassus flabellifer", "Palmyra palm", "Arecaceae", 30, "Evergreen", "Feb-Apr", False,
   "Toddy, jaggery and fibre; tolerates drought and salt", "Tamil Nadu:C;Andhra Pradesh:C;Odisha:C;Karnataka:O;West Bengal:O", "4 5 18",
   "Tala|Kannada;Taad|Hindi;Panai|Tamil")
sp("Phoenix sylvestris", "Wild date palm", "Arecaceae", 15, "Evergreen", "Jan-Mar", False,
   "Sap tapped for date-palm jaggery; hardy in dry land", "West Bengal:C;Odisha:C;Rajasthan:O;Gujarat:O;Uttar Pradesh:O", "4 5 13",
   "Khajoor|Hindi;Khejur|Bengali")
sp("Areca catechu", "Areca nut palm", "Arecaceae", 20, "Evergreen", "Feb-Mar", False,
   "Widely grown plantation palm for areca nut", "Karnataka:C;Kerala:C;Assam:C;West Bengal:O", "2 15",
   "Adike|Kannada;Supari|Hindi;Kamugu|Malayalam", intro=True)
# ---- Apocynaceae and Bignoniaceae
sp("Alstonia scholaris", "Devil tree", "Apocynaceae", 40, "Evergreen", "Oct-Dec", False,
   "Tall milky-latex tree; bark used in medicine; blackboard tree", "Kerala:C;Karnataka:C;West Bengal:C;Assam:C;Odisha:O", "1 2 3",
   "Haale mara|Kannada;Saptaparni|Hindi;Ezhilampala|Malayalam")
sp("Wrightia tinctoria", "Pala indigo", "Apocynaceae", 12, "Deciduous", "Mar-May", False,
   "Ivory-like wood used for Channapatna toys; indigo from leaves", "Karnataka:C;Tamil Nadu:C;Andhra Pradesh:C;Maharashtra:O;Telangana:C", "4 5",
   "Beppale|Kannada;Dudhi|Hindi;Palai|Tamil")
sp("Holarrhena pubescens", "Kutaj", "Apocynaceae", 12, "Deciduous", "Mar-Jun", False,
   "Medicinal bark and seeds; dry deciduous forest understorey", "Madhya Pradesh:C;Maharashtra:C;Odisha:C;Karnataka:O;Chhattisgarh:C", "3 4",
   "Kodasige|Kannada;Kutaj|Hindi")
sp("Oroxylum indicum", "Midnight horror", "Bignoniaceae", 12, "Deciduous", "Jun-Sep", False,
   "Bat-pollinated flowers; long sword-like pods; medicinal", "Assam:C;Meghalaya:O;Karnataka:O;Kerala:O;Odisha:O", "3 2 12",
   "Tatte|Kannada;Shyonaka|Hindi")
sp("Spathodea campanulata", "African tulip tree", "Bignoniaceae", 25, "Evergreen", "Nov-Mar", False,
   "Showy ornamental from Africa that can spread into forests", "Kerala:C;Karnataka:C;Tamil Nadu:O;Assam:O", "15 2",
   "Pichkari|Hindi;Rugmini|Malayalam", intro=True)
# ---- Fabaceae
sp("Delonix regia", "Gulmohar", "Fabaceae", 15, "Deciduous", "Apr-Jun", False,
   "Flamboyant avenue tree from Madagascar", "Karnataka:C;Maharashtra:C;West Bengal:C;Tamil Nadu:C;Delhi:C", "15",
   "Gulmohar|Hindi;Krishnachura|Bengali", intro=True)
sp("Pongamia pinnata", "Pongam", "Fabaceae", 18, "Deciduous", "Mar-Jun", False,
   "Nitrogen-fixing coastal and riverside tree; seed oil for biodiesel", "Karnataka:C;Tamil Nadu:C;Andhra Pradesh:C;Maharashtra:C;Odisha:C;West Bengal:O", "13 15 18",
   "Honge|Kannada;Karanj|Hindi;Pungai|Tamil;Kanuga|Telugu")
sp("Butea monosperma", "Flame of the forest", "Fabaceae", 15, "Deciduous", "Feb-Apr", False,
   "Palash; blazing orange spring flowers; lac host", "Madhya Pradesh:C;Chhattisgarh:C;Jharkhand:C;West Bengal:C;Karnataka:O;Uttar Pradesh:C;Telangana:C", "4 3",
   "Muttuga|Kannada;Palash|Hindi;Moduga|Telugu")
sp("Dalbergia sissoo", "Sissoo", "Fabaceae", 25, "Deciduous", "Mar-Apr", False,
   "Fast-growing timber; colonises river sand and gravel", "Punjab:C;Haryana:C;Uttar Pradesh:C;Bihar:C;Uttarakhand:C;Himachal Pradesh:O", "13 3",
   "Sheesham|Hindi;Sissoo|Hindi")
sp("Albizia lebbeck", "Siris", "Fabaceae", 25, "Deciduous", "Apr-Jun", False,
   "Spreading avenue and fodder tree; nitrogen fixer", "Uttar Pradesh:C;Karnataka:C;Tamil Nadu:C;Maharashtra:O;Delhi:C", "15 4",
   "Bage mara|Kannada;Siris|Hindi;Vaagai|Tamil")
sp("Vachellia nilotica", "Babul", "Fabaceae", 15, "Evergreen", "Jul-Nov", False,
   "Thorny dry-zone tree; tannin, gum and fodder", "Rajasthan:C;Gujarat:C;Maharashtra:C;Karnataka:C;Andhra Pradesh:C;Telangana:C", "5 4",
   "Karijali|Kannada;Babool|Hindi;Karuvelam|Tamil")
sp("Senegalia catechu", "Khair", "Fabaceae", 15, "Deciduous", "May-Jul", False,
   "Heartwood yields catechu (kattha); dry foothill forests", "Uttarakhand:C;Himachal Pradesh:C;Madhya Pradesh:C;Maharashtra:O;Karnataka:O", "4 3 7",
   "Kaggali|Kannada;Khair|Hindi")
sp("Tamarindus indica", "Tamarind", "Fabaceae", 25, "Evergreen", "Apr-Jun", False,
   "Long-lived shade and fruit tree across peninsular India", "Karnataka:C;Tamil Nadu:C;Andhra Pradesh:C;Maharashtra:C;Kerala:O;Telangana:C", "4 15",
   "Hunase|Kannada;Imli|Hindi;Puli|Tamil;Chinta|Telugu")
sp("Cassia fistula", "Indian laburnum", "Fabaceae", 15, "Deciduous", "Mar-May", False,
   "Golden-chain flowers; state flower of Kerala (Kanikkonna)", "Kerala:C;Karnataka:C;Tamil Nadu:C;Maharashtra:O;Odisha:O", "3 4 15",
   "Kakke|Kannada;Amaltas|Hindi;Konna|Malayalam")
sp("Bauhinia variegata", "Orchid tree", "Fabaceae", 12, "Deciduous", "Feb-Apr", False,
   "Kachnar; orchid-like flowers; buds eaten as a vegetable", "Uttarakhand:C;Himachal Pradesh:O;Madhya Pradesh:O;Karnataka:O", "4 12 15",
   "Kanchivala|Kannada;Kachnar|Hindi")
sp("Erythrina variegata", "Indian coral tree", "Fabaceae", 20, "Deciduous", "Jan-Mar", False,
   "Nitrogen-fixer; shade tree for pepper and coffee; red flowers", "Kerala:C;Karnataka:C;Tamil Nadu:O;West Bengal:O;Odisha:O", "18 13 15",
   "Haalivana|Kannada;Mandar|Hindi;Murikku|Malayalam")
sp("Prosopis cineraria", "Khejri", "Fabaceae", 12, "Evergreen", "Mar-May", False,
   "State tree of Rajasthan; lifeline of the Thar desert", "Rajasthan:C;Gujarat:C;Haryana:O;Punjab:O", "5",
   "Khejri|Hindi;Banni|Kannada")
sp("Samanea saman", "Rain tree", "Fabaceae", 30, "Deciduous", "Apr-Jun", False,
   "Huge umbrella canopy planted along avenues", "Karnataka:C;Tamil Nadu:C;Kerala:O;West Bengal:O", "15",
   "Male mara|Kannada;Thoongumoonji|Tamil", intro=True)
sp("Pterocarpus marsupium", "Indian kino tree", "Fabaceae", 30, "Deciduous", "Jun-Sep", False,
   "Prized timber and medicinal heartwood; over-harvested", "Karnataka:C;Maharashtra:O;Madhya Pradesh:O;Kerala:O;Andhra Pradesh:O;Chhattisgarh:O", "3 4",
   "Honne|Kannada;Bijasal|Hindi")
sp("Xylia xylocarpa", "Ironwood tree", "Fabaceae", 30, "Deciduous", "Mar-May", False,
   "Very hard, durable timber of deciduous forests", "Karnataka:C;Kerala:O;Tamil Nadu:O;Maharashtra:C;Madhya Pradesh:O", "3 2",
   "Jambe|Kannada;Irul|Tamil")
sp("Adenanthera pavonina", "Red sandalwood tree", "Fabaceae", 20, "Deciduous", "Mar-Jun", False,
   "Bright red seeds once used as jewellers' weights", "Kerala:O;Karnataka:O;West Bengal:O;Assam:O", "2 15",
   "Manjadi|Malayalam")
sp("Acacia auriculiformis", "Earleaf acacia", "Fabaceae", 20, "Evergreen", "Jun-Aug", False,
   "Fast-growing plantation tree from Australasia", "West Bengal:C;Odisha:C;Kerala:C", "15 18",
   "Akashmoni|Bengali", intro=True)
# ---- Meliaceae
sp("Toona ciliata", "Indian mahogany", "Meliaceae", 35, "Deciduous", "Mar-May", False,
   "Prized red timber (toon); heavily felled", "Uttarakhand:O;Assam:O;Karnataka:O;Kerala:R;Himachal Pradesh:O", "3 12 2",
   "Tun|Hindi;Chuvannakil|Malayalam")
sp("Chukrasia tabularis", "Chittagong wood", "Meliaceae", 35, "Deciduous", "Mar-May", False,
   "Fine timber tree of evergreen and moist forests", "Assam:C;Meghalaya:O;Kerala:O;Karnataka:O;West Bengal:O", "1 2 3",
   "Chikrassy|Hindi")
sp("Dysoxylum malabaricum", "White cedar", "Meliaceae", 40, "Evergreen", "Feb-Apr", True,
   "Western Ghats endemic timber tree of wet evergreen forest", "Kerala:O;Karnataka:O;Tamil Nadu:R", "1 2",
   "Vella agil|Malayalam")
sp("Melia azedarach", "Persian lilac", "Meliaceae", 20, "Deciduous", "Mar-Apr", False,
   "Fast-growing tree; seeds and leaves used as natural pesticide", "Uttarakhand:C;Himachal Pradesh:C;Karnataka:O;Maharashtra:O;Jammu and Kashmir:O", "12 15",
   "Bakain|Hindi;Malai bevu|Kannada")
# ---- Anacardiaceae, Burseraceae
sp("Semecarpus anacardium", "Marking nut", "Anacardiaceae", 15, "Deciduous", "Oct-Dec", False,
   "Nut juice used as indelible marking dye and in medicine", "Karnataka:C;Madhya Pradesh:C;Maharashtra:C;Odisha:O;Chhattisgarh:C", "3 4",
   "Geru|Kannada;Bhilawa|Hindi")
sp("Buchanania cochinchinensis", "Chironji", "Anacardiaceae", 15, "Deciduous", "Jan-Mar", False,
   "Seeds (chironji) used in sweets; tribal livelihood tree", "Madhya Pradesh:C;Chhattisgarh:C;Odisha:C;Karnataka:O;Jharkhand:C", "4 3",
   "Chironji|Hindi")
sp("Lannea coromandelica", "Indian ash tree", "Anacardiaceae", 20, "Deciduous", "Jan-Mar", False,
   "Gum, fibre and fodder from a leafless-in-summer tree", "Karnataka:C;Maharashtra:C;Odisha:C;Andhra Pradesh:C;Telangana:C", "4 3",
   "Jhingan|Hindi")
sp("Spondias pinnata", "Hog plum", "Anacardiaceae", 20, "Deciduous", "Mar-May", False,
   "Sour wild fruit used in pickles and curries", "Assam:C;Meghalaya:O;Kerala:O;Karnataka:O;Tripura:O", "2 3",
   "Ambade|Kannada;Amra|Hindi")
sp("Boswellia serrata", "Indian frankincense", "Burseraceae", 15, "Deciduous", "Dec-Feb", False,
   "Salai gum-resin; dry deciduous hill forests", "Madhya Pradesh:C;Gujarat:O;Rajasthan:O;Andhra Pradesh:O;Karnataka:O;Chhattisgarh:O", "4 5",
   "Salai|Hindi")
sp("Garuga pinnata", "Garuga", "Burseraceae", 20, "Deciduous", "Feb-Apr", False,
   "Moist deciduous forest tree with edible fruit", "Karnataka:C;Maharashtra:O;Madhya Pradesh:O;Odisha:O", "3 2", "")
sp("Canarium strictum", "Black dammar", "Burseraceae", 40, "Evergreen", "Mar-Apr", False,
   "Source of black dammar resin; evergreen forest giant", "Kerala:R;Karnataka:R;Tamil Nadu:R", "1 2", "")
# ---- Dipterocarpaceae, Myrtaceae
sp("Hopea parviflora", "Hopea", "Dipterocarpaceae", 40, "Evergreen", "Jan-Mar", True,
   "Western Ghats endemic timber tree of wet evergreen forest", "Kerala:O;Karnataka:O;Tamil Nadu:R", "1",
   "Kiralbogi|Kannada;Thambagam|Malayalam")
sp("Hopea ponga", "Ponga", "Dipterocarpaceae", 25, "Evergreen", "Feb-Apr", True,
   "Western Ghats endemic; stream-side evergreen forest", "Kerala:R;Karnataka:R", "1 13", "")
sp("Shorea tumbuggaia", "Tumbuggaia", "Dipterocarpaceae", 30, "Evergreen", "Mar-Apr", True,
   "Eastern Ghats endemic dipterocarp of dry evergreen forest", "Andhra Pradesh:R;Tamil Nadu:R", "16 4",
   "Jalari|Telugu")
sp("Dipterocarpus macrocarpus", "Hollong", "Dipterocarpaceae", 45, "Evergreen", "Mar-Apr", False,
   "State tree of Assam; towering evergreen of the north-east", "Assam:O;Tripura:R;Meghalaya:R;Arunachal Pradesh:R", "1 2",
   "Hollong|Assamese")
sp("Syzygium travancoricum", "Kulavettikkaya tree", "Myrtaceae", 20, "Evergreen", "Jan-Mar", True,
   "Rare Kerala endemic of Myristica swamps", "Kerala:R", "14", "")
sp("Eucalyptus globulus", "Blue gum", "Myrtaceae", 40, "Evergreen", "Nov-Feb", False,
   "Plantation tree of the Nilgiri hills; displaces native shola grassland", "Tamil Nadu:C;Karnataka:C;Kerala:C", "11 15",
   "Nilgiri|Hindi", intro=True)
# ---- Lythraceae, Lauraceae, Lecythidaceae
sp("Lagerstroemia speciosa", "Queen's crape myrtle", "Lythraceae", 20, "Deciduous", "Apr-Jun", False,
   "Showy pink flowers; valued timber (jarul)", "Kerala:O;Karnataka:O;Assam:C;West Bengal:O;Tripura:O", "2 3 13",
   "Holedasavala|Kannada;Jarul|Bengali;Ajhar|Assamese")
sp("Lagerstroemia parviflora", "Lendia", "Lythraceae", 20, "Deciduous", "Mar-May", False,
   "Hard timber of dry and moist deciduous forests", "Madhya Pradesh:C;Maharashtra:C;Karnataka:C;Odisha:C;Chhattisgarh:C", "3 4",
   "Chennangi|Kannada;Lendia|Hindi")
sp("Duabanga grandiflora", "Lampati", "Lythraceae", 30, "Deciduous", "Mar-May", False,
   "Fast-growing north-east tree with large flowers", "Assam:C;Meghalaya:O;Tripura:O;Arunachal Pradesh:O", "2 3",
   "Lampati|Assamese")
sp("Sonneratia caseolaris", "Mangrove apple", "Lythraceae", 15, "Evergreen", "Year-round", False,
   "Mangrove with breathing roots; flowers visited by fireflies and bats", "West Bengal:C;Odisha:O;Andhra Pradesh:R;Kerala:R;Andaman and Nicobar Islands:O", "6",
   "Orcha|Bengali")
sp("Cinnamomum verum", "Cinnamon", "Lauraceae", 15, "Evergreen", "Jan-Mar", False,
   "True cinnamon; spice from the inner bark", "Kerala:O;Karnataka:R;Tamil Nadu:R", "1 2",
   "Dalchini|Hindi;Karuvapatta|Malayalam")
sp("Cinnamomum camphora", "Camphor tree", "Lauraceae", 30, "Evergreen", "Mar-May", False,
   "Camphor-scented tree grown in hill plantations and gardens", "Uttarakhand:O;Tamil Nadu:O;Karnataka:O", "12 15",
   "Kapur|Hindi", intro=True)
sp("Persea macrantha", "Kulu", "Lauraceae", 25, "Evergreen", "Feb-Apr", False,
   "Bark mucilage used to bind incense sticks", "Karnataka:C;Kerala:O;Tamil Nadu:O", "1 2 11",
   "Gulmavu|Kannada;Kolamavu|Malayalam")
sp("Litsea glutinosa", "Soft bollygum", "Lauraceae", 15, "Evergreen", "Apr-Jun", False,
   "Small evergreen tree with sticky bark; medicinal", "Kerala:C;Karnataka:C;West Bengal:O;Assam:O", "2 3",
   "Maida lakdi|Hindi")
sp("Careya arborea", "Wild guava", "Lecythidaceae", 15, "Deciduous", "Mar-Apr", False,
   "Large cream flowers; fire-resistant bark", "Karnataka:C;Madhya Pradesh:C;Odisha:C;Maharashtra:C;Chhattisgarh:C", "3 4",
   "Kumbhi|Hindi")
sp("Barringtonia acutangula", "Indian oak", "Lecythidaceae", 15, "Evergreen", "Mar-Jun", False,
   "Swamp and stream-side tree with long red flower tassels", "Assam:C;West Bengal:C;Kerala:O;Odisha:O", "13",
   "Hijal|Hindi")
# ---- Rutaceae, Rubiaceae, Sapotaceae, Ebenaceae
sp("Aegle marmelos", "Bael", "Rutaceae", 15, "Deciduous", "May-Jun", False,
   "Sacred to Shiva; fruit used in medicine and sherbet", "Uttar Pradesh:C;Bihar:C;Karnataka:C;Madhya Pradesh:C;Odisha:O", "4 3 15",
   "Bilva|Kannada;Bael|Hindi;Vilvam|Tamil")
sp("Limonia acidissima", "Wood apple", "Rutaceae", 12, "Deciduous", "Mar-Jun", False,
   "Hard-shelled fruit used in chutneys; dry-zone tree", "Karnataka:C;Tamil Nadu:C;Andhra Pradesh:C;Maharashtra:O;Telangana:C", "4 5",
   "Belada|Kannada;Kaith|Hindi;Vilam|Tamil")
sp("Neolamarckia cadamba", "Kadam", "Rubiaceae", 30, "Deciduous", "Jun-Aug", False,
   "Fast-growing tree with ball-shaped flowers; Krishna lore", "West Bengal:C;Odisha:C;Assam:C;Kerala:O;Karnataka:O", "3 2",
   "Kadamba|Kannada;Kadam|Hindi")
sp("Haldina cordifolia", "Haldu", "Rubiaceae", 30, "Deciduous", "Jun-Aug", False,
   "Yellow-wood timber tree of moist deciduous forests", "Madhya Pradesh:C;Maharashtra:C;Karnataka:C;Odisha:C;Chhattisgarh:C", "3 4",
   "Arisintega|Kannada;Haldu|Hindi")
sp("Mitragyna parvifolia", "Kaim", "Rubiaceae", 25, "Deciduous", "May-Jul", False,
   "Riverside tree tolerant of seasonal flooding", "Madhya Pradesh:C;Uttar Pradesh:O;Maharashtra:O;Odisha:O", "13 3",
   "Kaim|Hindi")
sp("Madhuca longifolia", "Mahua", "Sapotaceae", 20, "Deciduous", "Mar-Apr", False,
   "Flowers and seed oil central to tribal livelihoods", "Chhattisgarh:C;Jharkhand:C;Madhya Pradesh:C;Odisha:C;Bihar:O;Telangana:C", "4 3",
   "Mahua|Hindi;Hippe|Kannada;Ippa|Telugu")
sp("Manilkara hexandra", "Khirni", "Sapotaceae", 15, "Evergreen", "Feb-Apr", False,
   "Slow-growing tree of dry evergreen forest; sweet fruit", "Gujarat:C;Tamil Nadu:C;Andhra Pradesh:O;Karnataka:O", "16 4 5",
   "Khirni|Hindi")
sp("Mimusops elengi", "Bakul", "Sapotaceae", 15, "Evergreen", "Apr-Jun", False,
   "Fragrant star-shaped flowers; evergreen shade tree", "Kerala:C;Karnataka:C;Tamil Nadu:C;West Bengal:O", "16 18 15",
   "Ranjal|Kannada;Bakul|Hindi;Ilanji|Tamil")
sp("Diospyros melanoxylon", "Tendu", "Ebenaceae", 15, "Deciduous", "Mar-May", False,
   "Leaves are the wrapper of beedi; large tribal livelihood", "Madhya Pradesh:C;Chhattisgarh:C;Odisha:C;Maharashtra:C;Jharkhand:C", "4 3",
   "Tendu|Hindi")
sp("Diospyros ebenum", "Ceylon ebony", "Ebenaceae", 20, "Evergreen", "Mar-Apr", False,
   "True ebony with black heartwood; rare and slow-growing", "Tamil Nadu:R;Kerala:R;Karnataka:R", "16 2",
   "Abnus|Hindi;Karungali|Tamil")
# ---- Phyllanthaceae, Euphorbiaceae, others
sp("Phyllanthus emblica", "Amla", "Phyllanthaceae", 15, "Deciduous", "Mar-May", False,
   "Vitamin-C rich fruit; one of the triphala fruits", "Madhya Pradesh:C;Karnataka:C;Tamil Nadu:C;Uttar Pradesh:C;Maharashtra:O;Telangana:C", "3 4 15",
   "Nelli|Kannada;Amla|Hindi;Nellikkai|Tamil")
sp("Bischofia javanica", "Bishop wood", "Phyllanthaceae", 30, "Evergreen", "Mar-Apr", False,
   "Swamp and stream-side forest tree with red wood", "Assam:C;Kerala:O;Karnataka:O;West Bengal:O", "14 13 2",
   "Uriam|Assamese")
sp("Mallotus philippensis", "Kamala", "Euphorbiaceae", 10, "Evergreen", "Nov-Mar", False,
   "Red fruit powder (kamala) used as a dye", "Himachal Pradesh:C;Uttarakhand:C;Karnataka:O;West Bengal:O", "3 12",
   "Kumkuma|Kannada;Kamala|Hindi")
sp("Putranjiva roxburghii", "Putranjiva", "Putranjivaceae", 15, "Evergreen", "Feb-Apr", False,
   "Seeds are strung as prayer and child-blessing beads", "Uttar Pradesh:C;Madhya Pradesh:O;Karnataka:O;Tamil Nadu:O", "15 3",
   "Putranjiva|Hindi")
sp("Trema orientalis", "Charcoal tree", "Cannabaceae", 10, "Evergreen", "Nov-Mar", False,
   "Pioneer tree that quickly colonises cleared forest", "Assam:C;Kerala:C;Karnataka:C;West Bengal:C", "3 12 2", "")
sp("Celtis australis", "Nettle tree", "Cannabaceae", 25, "Deciduous", "Mar-Apr", False,
   "Hill fodder tree with edible berries", "Uttarakhand:C;Himachal Pradesh:C;Jammu and Kashmir:O", "8 12",
   "Kharak|Hindi")
sp("Holoptelea integrifolia", "Indian elm", "Ulmaceae", 20, "Deciduous", "Jan-Mar", False,
   "Winged-fruit tree of plains and dry forests", "Karnataka:C;Maharashtra:C;Uttar Pradesh:C;Madhya Pradesh:O;Delhi:C", "4 3 15",
   "Tapasi|Hindi;Thapasi|Kannada")
# ---- Malvaceae
sp("Bombax ceiba", "Red silk cotton", "Malvaceae", 30, "Deciduous", "Jan-Mar", False,
   "Bare tree with huge red flowers in spring; thorny trunk", "Madhya Pradesh:C;Uttar Pradesh:C;Karnataka:C;Odisha:C;West Bengal:C;Bihar:C", "3 4",
   "Booruga|Kannada;Semal|Hindi;Mullilavu|Malayalam")
sp("Sterculia urens", "Gum karaya", "Malvaceae", 15, "Deciduous", "Dec-Feb", False,
   "Ghostly white bark; source of karaya gum", "Madhya Pradesh:C;Andhra Pradesh:C;Maharashtra:O;Karnataka:O;Telangana:C", "4 5",
   "Kullu|Hindi")
sp("Pterospermum acerifolium", "Kanak champa", "Malvaceae", 25, "Evergreen", "Apr-Jun", False,
   "Huge leaves and fragrant white flowers", "Assam:C;West Bengal:C;Odisha:O;Tripura:O", "3 2",
   "Kanak champa|Hindi")
sp("Grewia tiliifolia", "Dhaman", "Malvaceae", 20, "Deciduous", "Mar-May", False,
   "Strong, elastic timber used for tool handles", "Karnataka:C;Madhya Pradesh:C;Maharashtra:C;Chhattisgarh:C", "3 4",
   "Tadsal|Kannada;Dhaman|Hindi")
sp("Kydia calycina", "Pula", "Malvaceae", 12, "Deciduous", "Aug-Oct", False,
   "Small deciduous tree whose bark yields fibre", "Karnataka:O;Himachal Pradesh:O;Uttarakhand:O;Madhya Pradesh:O", "3 12",
   "Pula|Hindi")
# ---- Salicaceae, Sapindaceae, Oleaceae, Lamiaceae
sp("Salix tetrasperma", "Indian willow", "Salicaceae", 15, "Deciduous", "Jan-Mar", False,
   "Riverbank willow holding soil along streams", "Uttarakhand:C;Himachal Pradesh:C;West Bengal:O;Assam:O;Punjab:O", "13",
   "Bains|Hindi")
sp("Populus ciliata", "Himalayan poplar", "Salicaceae", 30, "Deciduous", "Mar-Apr", False,
   "Tall hill poplar of moist Himalayan valleys", "Himachal Pradesh:C;Uttarakhand:C;Jammu and Kashmir:O;Sikkim:O", "8 12",
   "Pahari pipal|Hindi")
sp("Schleichera oleosa", "Kusum", "Sapindaceae", 25, "Deciduous", "Feb-Mar", False,
   "Best lac host tree; oil from seeds", "Madhya Pradesh:C;Jharkhand:C;Odisha:C;Karnataka:O;Chhattisgarh:C", "4 3",
   "Kusum|Hindi;Sagade|Kannada")
sp("Sapindus emarginatus", "Soapnut", "Sapindaceae", 20, "Deciduous", "Apr-May", False,
   "Fruits used as natural soap", "Karnataka:C;Tamil Nadu:C;Andhra Pradesh:C;Maharashtra:O;Telangana:C", "4 15",
   "Ritha|Hindi;Antuvala|Kannada")
sp("Aesculus indica", "Indian horse chestnut", "Sapindaceae", 30, "Deciduous", "May-Jun", False,
   "Stately temperate tree with candle-like flower spikes", "Himachal Pradesh:C;Uttarakhand:C;Jammu and Kashmir:O", "8",
   "Pangar|Hindi;Bankhor|Hindi")
sp("Fraxinus micrantha", "Himalayan ash", "Oleaceae", 25, "Deciduous", "Apr-May", False,
   "Himalayan timber ash; over-lopped for fodder", "Himachal Pradesh:O;Uttarakhand:O;Jammu and Kashmir:R", "8 12", "")
sp("Nyctanthes arbor-tristis", "Night jasmine", "Oleaceae", 8, "Deciduous", "Aug-Dec", False,
   "Fragrant flowers open at dusk and fall at dawn; temple offering", "Uttar Pradesh:C;West Bengal:C;Madhya Pradesh:O;Karnataka:O", "3 15",
   "Parijata|Kannada;Harsingar|Hindi;Shiuli|Bengali")
sp("Gmelina arborea", "Gamhar", "Lamiaceae", 30, "Deciduous", "Feb-Apr", False,
   "Fast-growing plantation timber; light and durable", "Odisha:C;West Bengal:C;Karnataka:C;Kerala:C;Assam:C", "3 2",
   "Shivane|Kannada;Gamhar|Hindi;Kumizhu|Malayalam")
# ---- Himalayan trees
sp("Quercus leucotrichophora", "Banj oak", "Fagaceae", 25, "Evergreen", "Mar-May", False,
   "Keystone oak of the central Himalaya; fodder and water-holding forests", "Uttarakhand:C;Himachal Pradesh:C;Jammu and Kashmir:O", "8 12",
   "Banj|Hindi")
sp("Quercus semecarpifolia", "Kharsu oak", "Fagaceae", 30, "Evergreen", "Mar-May", False,
   "High-altitude oak of cold, misty forests", "Uttarakhand:C;Himachal Pradesh:C;Sikkim:O", "8 10",
   "Kharsu|Hindi")
sp("Castanopsis indica", "Indian chestnut", "Fagaceae", 30, "Evergreen", "Mar-May", False,
   "Common hill-forest tree of the east Himalaya and north-east", "Assam:C;Meghalaya:C;Sikkim:O;Arunachal Pradesh:O;Nagaland:O", "12 2",
   "Katus|Hindi")
sp("Betula utilis", "Himalayan birch", "Betulaceae", 20, "Deciduous", "May-Jun", False,
   "Papery bark (bhojpatra) once used for manuscripts; treeline species", "Uttarakhand:C;Himachal Pradesh:C;Sikkim:O;Jammu and Kashmir:O", "10 17",
   "Bhojpatra|Hindi")
sp("Alnus nepalensis", "Nepalese alder", "Betulaceae", 25, "Deciduous", "Aug-Oct", False,
   "Nitrogen-fixing pioneer that stabilises landslides", "Sikkim:C;Uttarakhand:C;Arunachal Pradesh:C;Himachal Pradesh:O;Nagaland:O", "12 8",
   "Utis|Nepali")
sp("Juglans regia", "Walnut", "Juglandaceae", 30, "Deciduous", "Apr-May", False,
   "Himalayan walnut; nuts and fine timber", "Jammu and Kashmir:C;Himachal Pradesh:C;Uttarakhand:C", "8 9",
   "Akhrot|Hindi")
sp("Prunus cerasoides", "Wild Himalayan cherry", "Rosaceae", 25, "Deciduous", "Oct-Dec", False,
   "Pink winter blossom (padam); cherry-blossom of the hills", "Uttarakhand:C;Himachal Pradesh:C;Meghalaya:C;Sikkim:O", "12 8",
   "Padam|Hindi")
sp("Pinus wallichiana", "Blue pine", "Pinaceae", 50, "Evergreen conifer", "Apr-Jun", False,
   "Long-needled pine of the upper temperate Himalaya", "Himachal Pradesh:C;Uttarakhand:C;Jammu and Kashmir:C;Sikkim:O", "8 10",
   "Kail|Hindi")
sp("Abies pindrow", "West Himalayan fir", "Pinaceae", 50, "Evergreen conifer", "Apr-May", False,
   "Dark conical fir of shaded moist slopes", "Himachal Pradesh:C;Uttarakhand:C;Jammu and Kashmir:C", "8 10", "")
sp("Pinus kesiya", "Khasi pine", "Pinaceae", 35, "Evergreen conifer", "Feb-Apr", False,
   "Three-needled pine of the Khasi hills", "Meghalaya:C;Nagaland:O;Manipur:O;Mizoram:O", "7 12",
   "Khasi pine|Hindi")
sp("Cupressus torulosa", "Himalayan cypress", "Cupressaceae", 30, "Evergreen conifer", "Mar-Apr", False,
   "Narrow conifer on limestone cliffs and dry slopes", "Uttarakhand:C;Himachal Pradesh:C;Jammu and Kashmir:O", "8 9",
   "Surai|Hindi")
# ---- Coastal and others
sp("Casuarina equisetifolia", "Beach she-oak", "Casuarinaceae", 30, "Evergreen", "Mar-Jun", False,
   "Wind-break along beaches; nitrogen fixer", "Tamil Nadu:C:I;Andhra Pradesh:C:I;Odisha:C:I;Andaman and Nicobar Islands:O:N", "18",
   "Savukku|Tamil")
sp("Garcinia indica", "Kokum", "Clusiaceae", 15, "Evergreen", "Nov-Feb", True,
   "Western Ghats endemic; kokum fruit and butter", "Karnataka:C;Goa:C;Maharashtra:C;Kerala:O", "1 2",
   "Murugalu|Kannada;Kokum|Hindi;Aamsul|Marathi")
sp("Mesua ferrea", "Ceylon ironwood", "Calophyllaceae", 30, "Evergreen", "Mar-Jun", False,
   "Fragrant white flowers (nagkesar); heavy ironwood timber", "Assam:O;Kerala:O;Karnataka:O;West Bengal:O;Tripura:O", "1 2",
   "Nagkesar|Hindi;Surahonne|Kannada;Nahar|Assamese")
sp("Calophyllum inophyllum", "Alexandrian laurel", "Calophyllaceae", 20, "Evergreen", "Jun-Aug", False,
   "Coastal tree; oil (undi) from seeds; stands salt spray", "Kerala:C;Karnataka:C;Tamil Nadu:C;Andaman and Nicobar Islands:C;Odisha:O", "18",
   "Surahonne|Kannada;Punnai|Tamil;Undi|Marathi")
sp("Myristica malabarica", "Malabar nutmeg", "Myristicaceae", 25, "Evergreen", "Jan-Mar", True,
   "False nutmeg of the Western Ghats swamp forests", "Kerala:O;Karnataka:R;Goa:R", "14 1",
   "Rampatri|Hindi")
sp("Knema attenuata", "Knema", "Myristicaceae", 25, "Evergreen", "Feb-Apr", False,
   "Evergreen forest tree; red-arilled seeds", "Kerala:O;Karnataka:O", "1 14", "")
sp("Elaeocarpus ganitrus", "Rudraksha", "Elaeocarpaceae", 30, "Evergreen", "Apr-May", False,
   "Blue-berried tree whose seeds are the sacred rudraksha beads", "Uttarakhand:R;Assam:O;Arunachal Pradesh:O;Sikkim:R", "12 2",
   "Rudraksha|Hindi")
sp("Magnolia champaca", "Champak", "Magnoliaceae", 30, "Evergreen", "Jun-Sep", False,
   "Fragrant orange-yellow flowers; sacred and ornamental", "Assam:O;Meghalaya:O;Kerala:O;Karnataka:O", "1 2",
   "Sampige|Kannada;Champa|Hindi;Chempakam|Malayalam")
sp("Bruguiera gymnorhiza", "Large-leafed mangrove", "Rhizophoraceae", 20, "Evergreen", "Year-round", False,
   "Knee-rooted mangrove of the inner tidal forest", "West Bengal:C;Odisha:O;Kerala:R;Andaman and Nicobar Islands:C", "6",
   "Kankra|Bengali")
sp("Avicennia marina", "Grey mangrove", "Acanthaceae", 15, "Evergreen", "Year-round", False,
   "Salt-excreting mangrove; the most widespread on India's coasts", "Gujarat:C;Maharashtra:C;Kerala:O;West Bengal:C;Odisha:C", "6",
   "Tivar|Marathi")
sp("Moringa oleifera", "Drumstick tree", "Moringaceae", 10, "Deciduous", "Jan-Mar", False,
   "Nutritious pods and leaves; native to the sub-Himalayan foothills", "Tamil Nadu:C;Karnataka:C;Andhra Pradesh:C;Uttar Pradesh:O;Telangana:C", "4 15",
   "Nuggekayi|Kannada;Sahjan|Hindi;Murungai|Tamil")
sp("Ailanthus excelsa", "Maharukh", "Simaroubaceae", 25, "Deciduous", "Feb-Mar", False,
   "Fast-growing tree of dry regions; light wood for matchsticks", "Gujarat:C;Rajasthan:O;Maharashtra:O;Karnataka:O;Madhya Pradesh:O", "4 5",
   "Maharukh|Hindi;Doddabevu|Kannada")
sp("Alangium salviifolium", "Sage-leaved alangium", "Cornaceae", 12, "Deciduous", "Mar-Apr", False,
   "Thorny small tree of dry forests; medicinal root bark", "Karnataka:C;Tamil Nadu:O;Maharashtra:O;Madhya Pradesh:O", "4 5",
   "Ankol|Hindi;Ankole|Kannada")
sp("Dillenia indica", "Elephant apple", "Dilleniaceae", 15, "Evergreen", "May-Jul", False,
   "Large leaves and big white flowers; fruit eaten by elephants", "Assam:C;Meghalaya:O;West Bengal:O;Tripura:O", "13 2",
   "Chalta|Hindi;Ou-tenga|Assamese")
sp("Ziziphus mauritiana", "Indian jujube", "Rhamnaceae", 12, "Evergreen", "Aug-Nov", False,
   "Thorny fruit tree of dry regions (ber)", "Rajasthan:C;Maharashtra:C;Karnataka:C;Gujarat:C;Haryana:C", "5 4",
   "Ber|Hindi;Elachi hannu|Kannada")
sp("Strychnos nux-vomica", "Strychnine tree", "Loganiaceae", 15, "Deciduous", "Mar-May", False,
   "Poisonous seeds used in traditional medicine", "Kerala:C;Karnataka:O;Tamil Nadu:O;Odisha:O", "3 2",
   "Kuchla|Hindi;Kaasarkana|Kannada")
sp("Cordia dichotoma", "Lasora", "Boraginaceae", 12, "Deciduous", "Feb-Apr", False,
   "Sticky fruits eaten as vegetable and pickled", "Rajasthan:C;Uttar Pradesh:C;Karnataka:O;Maharashtra:O;Punjab:O", "4 5",
   "Lasora|Hindi")
sp("Salvadora persica", "Toothbrush tree", "Salvadoraceae", 7, "Evergreen", "Jan-Mar", False,
   "Twigs (meswak) used as natural toothbrushes; desert scrub", "Rajasthan:C;Gujarat:C", "5",
   "Pilu|Hindi;Meswak|Hindi")

# ---- Trees of classical Ayurvedic groups and materia medica (Dashamoola, Panchavalkala, Triphala and single drugs)
set_batch("Ayurvedic tree groups", "")          # the reference text is built from the species' traditional-use rows
sp("Ficus virens", "White fig", "Moraceae", 20, "Deciduous", "Mar-May", False,
   "Plaksha: one of the five milky-barked figs of Panchavalkala; a sacred-grove tree",
   "Karnataka:C;Kerala:O;Uttar Pradesh:O;Assam:O;Himachal Pradesh:O;Madhya Pradesh:O", "3 2 15",
   "Pilkhan|Hindi;Plaksha|Sanskrit")
sp("Thespesia populnea", "Portia tree", "Malvaceae", 15, "Evergreen", "Year-round", False,
   "Parisha: coastal tree whose bark belongs to Panchavalkala; heart-shaped leaves",
   "Kerala:C;Karnataka:C;Tamil Nadu:C;Andhra Pradesh:O;Odisha:O;Andaman and Nicobar Islands:C;West Bengal:O", "18 6 15",
   "Paras peepal|Hindi;Parisha|Sanskrit")
sp("Premna serratifolia", "Headache tree", "Lamiaceae", 8, "Deciduous", "Jan-Mar", False,
   "Agnimantha: its root is one of the five trees of the Brihat Panchamula group in Dashamoola",
   "Kerala:O;Karnataka:O;Tamil Nadu:C;Maharashtra:O;Odisha:O;West Bengal:O;Andaman and Nicobar Islands:C", "2 3 18",
   "Arni|Hindi;Agnimantha|Sanskrit")
sp("Stereospermum chelonoides", "Parul", "Bignoniaceae", 25, "Deciduous", "Mar-May", False,
   "Patala: its root is one of the five trees of the Brihat Panchamula group in Dashamoola; fragrant flowers",
   "Karnataka:O;Kerala:O;Maharashtra:O;Madhya Pradesh:O;Odisha:O;Assam:O;West Bengal:O", "3 2",
   "Padri|Hindi;Patala|Sanskrit")
sp("Symplocos racemosa", "Lodh tree", "Symplocaceae", 8, "Evergreen", "Nov-Feb", False,
   "Lodhra: bark used in Ayurvedic formulations and as a dye mordant",
   "Uttarakhand:O;Assam:O;West Bengal:O;Odisha:O;Bihar:O", "12 3",
   "Lodh|Hindi;Lodhra|Sanskrit")
sp("Cinnamomum tamala", "Indian bay leaf", "Lauraceae", 15, "Evergreen", "Mar-May", False,
   "Tejapatra: the aromatic leaf (tejpat) used as spice and in Ayurveda",
   "Uttarakhand:O;Himachal Pradesh:O;Sikkim:O;Meghalaya:O;Assam:O;Arunachal Pradesh:O", "12 8",
   "Tejpat|Hindi;Tejapatra|Sanskrit")
sp("Tecomella undulata", "Rohida", "Bignoniaceae", 10, "Deciduous", "Feb-Apr", False,
   "State flower of Rajasthan; Rohitaka of Ayurveda; desert timber tree",
   "Rajasthan:C;Gujarat:O;Haryana:R;Punjab:R", "5",
   "Rohida|Hindi;Rohitaka|Sanskrit")
sp("Crateva magna", "Garlic pear", "Capparaceae", 15, "Deciduous", "Mar-May", False,
   "Varuna: riverside tree whose bark is traditionally used in Ayurveda",
   "Karnataka:O;Maharashtra:O;Uttar Pradesh:O;Odisha:O;West Bengal:O;Assam:O", "13 15",
   "Barna|Hindi;Varuna|Sanskrit")
sp("Myrica esculenta", "Box myrtle", "Myricaceae", 15, "Evergreen", "Feb-Apr", False,
   "Katphala: Himalayan fruit tree; bark traditionally used in Ayurveda",
   "Uttarakhand:C;Himachal Pradesh:C;Sikkim:O;Meghalaya:O;Arunachal Pradesh:O;Nagaland:O", "12 8",
   "Kaiphal|Hindi;Katphala|Sanskrit")
sp("Myristica fragrans", "Nutmeg", "Myristicaceae", 20, "Evergreen", "Year-round", False,
   "Jatiphala: spice tree cultivated in Kerala and Tamil Nadu (native to the Moluccas)",
   "Kerala:C;Tamil Nadu:O;Karnataka:R", "1 15",
   "Jaiphal|Hindi;Jatiphala|Sanskrit;Jathikka|Malayalam", intro=True)
sp("Syzygium aromaticum", "Clove", "Myrtaceae", 15, "Evergreen", "Year-round", False,
   "Lavanga: spice tree grown in Kerala and Tamil Nadu (native to the Moluccas)",
   "Kerala:O;Tamil Nadu:O", "1 15",
   "Laung|Hindi;Lavanga|Sanskrit;Grambu|Malayalam", intro=True)
sp("Garcinia gummi-gutta", "Malabar tamarind", "Clusiaceae", 18, "Evergreen", "Dec-Mar", False,
   "Dried fruit rind (kodampuli) used in Kerala cooking and Ayurveda",
   "Kerala:C;Karnataka:C;Tamil Nadu:O;Goa:O;Maharashtra:R", "1 2",
   "Kodampuli|Malayalam")
sp("Terminalia catappa", "Indian almond", "Combretaceae", 25, "Deciduous", "Mar-Jun", False,
   "Layered coastal shade tree; the kernel is eaten",
   "Kerala:C;Karnataka:C;Tamil Nadu:C;Andaman and Nicobar Islands:C;West Bengal:O;Odisha:O", "18 15",
   "Badam|Hindi")
sp("Punica granatum", "Pomegranate", "Lythraceae", 6, "Deciduous", "Apr-Jun", False,
   "Dadima: fruit tree cultivated across India; native to Iran",
   "Maharashtra:C;Karnataka:C;Rajasthan:O;Gujarat:O;Himachal Pradesh:O;Jammu and Kashmir:O", "4 5 15",
   "Anar|Hindi;Dalimbe|Kannada;Dadima|Sanskrit", intro=True)
sp("Citrus medica", "Citron", "Rutaceae", 5, "Evergreen", "Mar-Apr", False,
   "Matulunga: the citron, native to north-east India and grown for its fragrant fruit",
   "Assam:O:N;Meghalaya:O:N;Arunachal Pradesh:O:N;Karnataka:R:I", "2 15",
   "Bijora|Hindi;Bijapura|Sanskrit", intro=True)
sp("Zanthoxylum armatum", "Toothache tree", "Rutaceae", 8, "Deciduous", "Mar-May", False,
   "Tumburu: Himalayan spice (timur) with a numbing, pepper-like fruit",
   "Uttarakhand:C;Himachal Pradesh:C;Sikkim:O;Jammu and Kashmir:O;Arunachal Pradesh:O", "12 8",
   "Timur|Nepali;Tumburu|Sanskrit")
sp("Murraya koenigii", "Curry tree", "Rutaceae", 6, "Evergreen", "Mar-May", False,
   "Kaidarya: the curry-leaf tree of Indian kitchens",
   "Karnataka:C;Kerala:C;Tamil Nadu:C;Andhra Pradesh:C;Maharashtra:O;Uttarakhand:O;Odisha:O", "3 15",
   "Karibevu|Kannada;Kadi patta|Hindi;Kaidarya|Sanskrit;Karivepila|Malayalam")
sp("Hardwickia binata", "Anjan", "Fabaceae", 25, "Deciduous", "Sep-Nov", False,
   "Anjana: hard timber of the Deccan dry forests; leaves are two-lobed",
   "Karnataka:C;Andhra Pradesh:C;Tamil Nadu:O;Maharashtra:O;Telangana:C;Madhya Pradesh:O", "4 5",
   "Anjan|Hindi;Anjana|Sanskrit")
sp("Vachellia leucophloea", "White-barked acacia", "Fabaceae", 15, "Deciduous", "Aug-Nov", False,
   "Arimeda: dry-zone acacia with pale bark used for fibre and tanning",
   "Tamil Nadu:C;Karnataka:C;Andhra Pradesh:C;Rajasthan:O;Maharashtra:C;Gujarat:C;Telangana:C", "5 4",
   "Reunja|Hindi;Bilijali|Kannada;Arimeda|Sanskrit")
sp("Anogeissus latifolia", "Axlewood", "Combretaceae", 30, "Deciduous", "Jun-Aug", False,
   "Dhava: source of gum ghatti; strong timber of dry deciduous forests",
   "Karnataka:C;Madhya Pradesh:C;Maharashtra:C;Odisha:C;Andhra Pradesh:C;Chhattisgarh:C;Telangana:C", "4 3",
   "Dhaura|Hindi;Dindiga|Kannada;Dhava|Sanskrit")
sp("Bridelia retusa", "Spinous kino tree", "Phyllanthaceae", 20, "Deciduous", "Aug-Oct", False,
   "Khaja: moist deciduous forest tree; bark used for tanning",
   "Karnataka:C;Maharashtra:C;Odisha:C;West Bengal:O;Assam:O;Madhya Pradesh:O", "3 2",
   "Khaja|Hindi")
sp("Bauhinia racemosa", "Apta tree", "Fabaceae", 8, "Deciduous", "Mar-May", False,
   "Ashmantaka: its leaves are exchanged as 'gold' at Dussehra",
   "Maharashtra:C;Karnataka:O;Madhya Pradesh:O;Gujarat:O", "4 5",
   "Aapta|Marathi;Ashmantaka|Sanskrit")

# ---- Further trees, grouped by flora. The group and the books to verify with are stored in species_provenance.
# The species lists were compiled from general knowledge of these floras; the books named are for CHECKING the entries.
set_batch("Himalayan flora", "Compiled from general knowledge of the Himalayan flora; verify with Champion and Seth (1968), "
                             "A Revised Survey of the Forest Types of India, and Polunin and Stainton, Flowers of the Himalaya")
sp("Platanus orientalis", "Chinar", "Platanaceae", 30, "Deciduous", "Mar-Apr", False,
   "State tree of Jammu and Kashmir; the great shade tree of Kashmir gardens (introduced from West Asia)",
   "Jammu and Kashmir:C;Himachal Pradesh:R", "8 9", "Chinar|Hindi", intro=True)
sp("Picea smithiana", "Morinda spruce", "Pinaceae", 50, "Evergreen conifer", "Apr-May", False,
   "West Himalayan spruce; timber and pulp tree of cool, moist slopes", "Himachal Pradesh:C;Uttarakhand:O;Jammu and Kashmir:O", "8 9 10", "Rai|Hindi")
sp("Abies spectabilis", "East Himalayan fir", "Pinaceae", 40, "Evergreen conifer", "May-Jun", False,
   "Tall fir of the upper Himalayan forests below the treeline", "Uttarakhand:O;Sikkim:C;Arunachal Pradesh:O;Himachal Pradesh:R", "10")
sp("Tsuga dumosa", "Himalayan hemlock", "Pinaceae", 40, "Evergreen conifer", "Apr-May", False,
   "Conifer of the cool, foggy east Himalaya", "Sikkim:C;Arunachal Pradesh:O;Uttarakhand:R", "8 10")
sp("Larix griffithii", "Himalayan larch", "Pinaceae", 25, "Deciduous", "Apr-May", False,
   "A deciduous conifer, golden in autumn, of the eastern Himalaya", "Sikkim:O;Arunachal Pradesh:R", "10")
sp("Magnolia campbellii", "Campbell's magnolia", "Magnoliaceae", 25, "Deciduous", "Feb-Apr", False,
   "Spectacular pink-flowered magnolia of the east Himalaya", "Sikkim:O;Arunachal Pradesh:O;West Bengal:R", "8 12")
sp("Acer oblongum", "Himalayan maple", "Sapindaceae", 20, "Evergreen", "Mar-May", False,
   "Evergreen maple of the Himalayan foothills", "Uttarakhand:O;Himachal Pradesh:O;Sikkim:O;Meghalaya:O", "12")
sp("Juniperus recurva", "Drooping juniper", "Cupressaceae", 15, "Evergreen conifer", "Apr-May", False,
   "Hardy juniper of high-altitude scrub and the treeline", "Uttarakhand:O;Sikkim:O;Himachal Pradesh:O", "10 17")
sp("Schima wallichii", "Needlewood", "Theaceae", 30, "Evergreen", "Apr-Jun", False,
   "Fast-growing hill-forest tree of the north-east and east Himalaya",
   "Assam:C;Meghalaya:C;Sikkim:O;Arunachal Pradesh:O;Nagaland:O;Mizoram:O;Manipur:O;West Bengal:O", "12 2", "Chilauni|Hindi")
sp("Phoebe hainesiana", "Uningthou", "Lauraceae", 30, "Evergreen", "Mar-May", False,
   "State tree of Manipur; prized timber of the north-east hills", "Manipur:O;Assam:R", "2 12")
sp("Terminalia myriocarpa", "Hollock", "Combretaceae", 40, "Evergreen", "Jun-Aug", False,
   "Large timber tree of the Assam and north-east plains and foothills",
   "Assam:C;Arunachal Pradesh:O;Meghalaya:O;Tripura:O;Nagaland:O", "1 2", "Hollock|Assamese")

set_batch("Western Ghats flora", "Compiled from general knowledge of the Western Ghats flora; verify with Gamble, Flora of the Presidency of "
                                 "Madras, and Ramesh and Pascal, Atlas of Endemics of the Western Ghats (1997)")
sp("Cullenia exarillata", "Wild jack", "Malvaceae", 40, "Evergreen", "Dec-Mar", True,
   "Western Ghats endemic; a key food tree of the lion-tailed macaque", "Kerala:C;Karnataka:O;Tamil Nadu:O", "1", "Vente|Malayalam")
sp("Vateria macrocarpa", "Big-fruited white dammar", "Dipterocarpaceae", 40, "Evergreen", "Jan-Mar", True,
   "Rare Western Ghats endemic dipterocarp", "Kerala:R", "1")
sp("Kingiodendron pinnatum", "Kingiodendron", "Fabaceae", 35, "Evergreen", "Mar-May", True,
   "Western Ghats endemic of wet evergreen forest; resin-bearing", "Kerala:R;Karnataka:R", "1")
sp("Gluta travancorica", "Travancore gluta", "Anacardiaceae", 30, "Evergreen", "Feb-Apr", True,
   "Rare Western Ghats endemic of wet evergreen and swamp forest", "Kerala:R;Tamil Nadu:R", "1 14")
sp("Palaquium ellipticum", "Pali", "Sapotaceae", 35, "Evergreen", "Jan-Mar", True,
   "Large Western Ghats evergreen tree; gutta-percha relative", "Kerala:O;Karnataka:O;Tamil Nadu:R", "1", "Pali|Malayalam")
sp("Gymnacranthera canarica", "Gymnacranthera", "Myristicaceae", 25, "Evergreen", "Jan-Mar", True,
   "Western Ghats endemic of Myristica swamps", "Kerala:O;Karnataka:O;Goa:R", "14 1")
sp("Lagerstroemia microcarpa", "Benteak", "Lythraceae", 30, "Deciduous", "Apr-Jun", False,
   "Prime timber of the Western Ghats moist deciduous forests", "Karnataka:C;Kerala:C;Maharashtra:O;Goa:O;Tamil Nadu:O", "3 2", "Nandi|Kannada")
sp("Holigarna arnottiana", "Holigarna", "Anacardiaceae", 30, "Evergreen", "Feb-Apr", False,
   "Western Ghats evergreen tree with an irritant sap", "Karnataka:C;Kerala:O;Goa:O;Maharashtra:O", "1 2")
sp("Hydnocarpus pentandrus", "Chaulmoogra", "Achariaceae", 20, "Evergreen", "Jan-Mar", False,
   "Seed oil (chaulmoogra) is traditionally used for skin conditions", "Karnataka:O;Kerala:O;Maharashtra:O;Goa:O", "1 2",
   "Tuvaraka|Sanskrit")
sp("Garcinia morella", "Gamboge tree", "Clusiaceae", 15, "Evergreen", "Feb-Apr", False,
   "Yellow resin (gamboge) used in paints and traditional medicine", "Karnataka:O;Kerala:O;Maharashtra:R;Tamil Nadu:R;Assam:O", "1 2")
sp("Chloroxylon swietenia", "Satinwood", "Rutaceae", 20, "Deciduous", "Mar-May", False,
   "Durable Deccan timber tree with fine satin-like grain", "Karnataka:C;Andhra Pradesh:C;Tamil Nadu:C;Telangana:C;Maharashtra:O", "4 5")
sp("Pterocarpus dalbergioides", "Andaman padauk", "Fabaceae", 35, "Deciduous", "Mar-May", False,
   "Prized timber of the Andaman Islands", "Andaman and Nicobar Islands:C", "2 3")
sp("Cinnamomum malabatrum", "Malabar cinnamon", "Lauraceae", 15, "Evergreen", "Jan-Mar", False,
   "Aromatic Western Ghats cinnamon; leaves and bark are used as spice", "Kerala:C;Karnataka:O;Tamil Nadu:O", "1 2")
sp("Corypha umbraculifera", "Talipot palm", "Arecaceae", 25, "Evergreen", "Once in a lifetime", False,
   "Giant palm that flowers once after decades and then dies; leaves used for writing", "Kerala:O;Karnataka:R;Tamil Nadu:R", "2 15",
   "Kudapana|Malayalam")
sp("Caryota urens", "Fishtail palm", "Arecaceae", 20, "Evergreen", "Year-round", False,
   "Sap is tapped for toddy and jaggery; starch (sago) from the trunk", "Kerala:C;Karnataka:C;Goa:O;Maharashtra:O;Assam:O;West Bengal:O", "1 2")

set_batch("Mangrove and coastal flora", "Compiled from general knowledge of Indian mangroves and coasts; verify with Naskar and Mandal, "
                                        "Ecology and Biodiversity of Indian Mangroves (1999), and Champion and Seth (1968)")
sp("Rhizophora apiculata", "Tall-stilt mangrove", "Rhizophoraceae", 25, "Evergreen", "Year-round", False,
   "Stilt-rooted mangrove of the Sundarbans, Odisha and the Andaman Islands", "West Bengal:O;Odisha:O;Andaman and Nicobar Islands:C;Tamil Nadu:R", "6")
sp("Ceriops tagal", "Spurred mangrove", "Rhizophoraceae", 8, "Evergreen", "Year-round", False,
   "Small mangrove of the upper tidal zone; tannin from the bark", "West Bengal:O;Odisha:O;Andaman and Nicobar Islands:C;Gujarat:R", "6")
sp("Excoecaria agallocha", "Blinding tree", "Euphorbiaceae", 12, "Deciduous", "Year-round", False,
   "Milky-sap mangrove; the sap irritates the eyes", "West Bengal:C;Odisha:C;Andhra Pradesh:O;Tamil Nadu:O;Andaman and Nicobar Islands:O", "6",
   "Gewa|Bengali;Geva|Hindi")
sp("Xylocarpus granatum", "Cannonball mangrove", "Meliaceae", 15, "Evergreen", "Year-round", False,
   "Mangrove with large round fruits and buttressed roots", "West Bengal:O;Odisha:O;Andaman and Nicobar Islands:O", "6", "Dhundul|Bengali")
sp("Aegiceras corniculatum", "River mangrove", "Primulaceae", 6, "Evergreen", "Year-round", False,
   "Shrubby mangrove that excretes salt through its leaves", "West Bengal:C;Odisha:O;Andhra Pradesh:O;Maharashtra:O;Kerala:R", "6", "Khalsi|Bengali")
sp("Avicennia officinalis", "Indian mangrove", "Acanthaceae", 15, "Evergreen", "Year-round", False,
   "Common mangrove with pencil-like breathing roots", "West Bengal:C;Odisha:C;Maharashtra:O;Kerala:O;Tamil Nadu:O;Andaman and Nicobar Islands:O", "6")
sp("Sonneratia alba", "Sea apple mangrove", "Lythraceae", 15, "Evergreen", "Year-round", False,
   "Seaward mangrove pollinated by bats and moths", "Andaman and Nicobar Islands:C;Odisha:R;West Bengal:R", "6")
sp("Heritiera littoralis", "Looking-glass mangrove", "Malvaceae", 20, "Evergreen", "Year-round", False,
   "Back-mangrove tree with silvery leaf undersides and buoyant fruit", "Andaman and Nicobar Islands:O;Odisha:R;West Bengal:R", "6 18")
sp("Nypa fruticans", "Nipa palm", "Arecaceae", 9, "Evergreen", "Year-round", False,
   "Mangrove palm of tidal creeks; leaves used for thatch", "West Bengal:O;Odisha:R;Andaman and Nicobar Islands:O", "6", "Golpata|Bengali")
sp("Hibiscus tiliaceus", "Sea hibiscus", "Malvaceae", 10, "Evergreen", "Year-round", False,
   "Coastal tree with yellow flowers that turn red; fibre from the bark", "Kerala:O;Tamil Nadu:O;Andaman and Nicobar Islands:C;West Bengal:O", "18 6")
sp("Sterculia foetida", "Java olive", "Malvaceae", 30, "Deciduous", "Jan-Mar", False,
   "Tall coastal and dry-forest tree with red fruit", "Karnataka:O;Kerala:O;Tamil Nadu:O;Maharashtra:O;Andaman and Nicobar Islands:C", "18 2")

set_batch("Arid-zone flora", "Compiled from general knowledge of the arid zone; verify with Bhandari, Flora of the Indian Desert (1978), "
                             "and Champion and Seth (1968)")
sp("Salvadora oleoides", "Jal", "Salvadoraceae", 8, "Evergreen", "Jan-Mar", False,
   "Sweet-fruited desert tree; shade and fodder in the Thar", "Rajasthan:C;Gujarat:C;Haryana:O;Punjab:O", "5", "Jal|Hindi")
sp("Balanites aegyptiaca", "Desert date", "Zygophyllaceae", 10, "Evergreen", "Jun-Aug", False,
   "Thorny drought-hardy tree; fruit and seed oil", "Rajasthan:C;Gujarat:C;Maharashtra:O;Karnataka:O;Telangana:O", "5 4",
   "Hingot|Hindi;Ingudi|Sanskrit")
sp("Vachellia senegal", "Gum arabic tree", "Fabaceae", 6, "Deciduous", "Aug-Oct", False,
   "Source of gum arabic in the dry zone", "Rajasthan:C;Gujarat:C;Haryana:O", "5", "Kumta|Hindi")
sp("Capparis decidua", "Karir", "Capparaceae", 6, "Evergreen", "Mar-Apr", False,
   "Leafless thorny desert shrub-tree with red flowers; unripe fruit eaten", "Rajasthan:C;Gujarat:C;Haryana:O;Punjab:O", "5",
   "Kair|Hindi;Karira|Sanskrit")
sp("Prosopis juliflora", "Mesquite", "Fabaceae", 12, "Evergreen", "Year-round", False,
   "Invasive tree from tropical America that has spread across dry India", "Rajasthan:C;Gujarat:C;Tamil Nadu:C;Karnataka:C;Andhra Pradesh:C", "5 4",
   "Vilayati babool|Hindi;Seemai karuvelam|Tamil", intro=True)

set_batch("Ayurvedic materia medica", "Compiled from the classical Ayurvedic drug lists; verify with the Ayurvedic Pharmacopoeia of India "
                                      "and Kirtikar and Basu, Indian Medicinal Plants")
sp("Ficus hispida", "Hairy fig", "Moraceae", 8, "Evergreen", "Year-round", False,
   "Kakodumbara: small fig whose fruits grow on the trunk", "Karnataka:O;Kerala:C;West Bengal:O;Assam:O;Odisha:O", "13 2",
   "Kakodumbara|Sanskrit;Kath gular|Hindi")
sp("Artocarpus lacucha", "Monkey jack", "Moraceae", 20, "Deciduous", "Mar-May", False,
   "Lakucha: sour fruit and timber tree", "West Bengal:O;Assam:O;Uttar Pradesh:O;Bihar:O", "3 2", "Lakucha|Sanskrit;Barhal|Hindi")
sp("Streblus asper", "Siamese rough bush", "Moraceae", 8, "Evergreen", "Jan-Mar", False,
   "Shakhotaka: small rough-leaved tree; its twigs are used as chewing sticks",
   "Karnataka:C;Kerala:C;Tamil Nadu:C;West Bengal:O;Madhya Pradesh:O", "3 4", "Shakhotaka|Sanskrit;Sehora|Hindi")
sp("Morinda tinctoria", "Indian mulberry", "Rubiaceae", 10, "Evergreen", "Mar-Jun", False,
   "Achuka: small tree whose root gives a red dye", "Karnataka:C;Tamil Nadu:C;Andhra Pradesh:O;Kerala:O;Maharashtra:O", "4 3", "Achuka|Sanskrit")
sp("Morinda citrifolia", "Noni", "Rubiaceae", 8, "Evergreen", "Year-round", False,
   "Coastal fruit tree; the pungent fruit is the noni", "Kerala:C;Tamil Nadu:C;Andaman and Nicobar Islands:C;Karnataka:O;Odisha:O", "18 2", "Noni|English")
sp("Dillenia pentagyna", "Karmal", "Dilleniaceae", 15, "Deciduous", "Mar-May", False,
   "Large-leaved tree of moist deciduous forest", "Karnataka:C;Maharashtra:O;Madhya Pradesh:O;Odisha:C;Assam:O;Chhattisgarh:O", "3 2", "Karmal|Hindi")
sp("Diospyros peregrina", "Gaub persimmon", "Ebenaceae", 10, "Evergreen", "Mar-May", False,
   "Tinduka: small persimmon whose fruit sap is used as a glue", "West Bengal:O;Odisha:O;Karnataka:O;Maharashtra:O", "3 2",
   "Tinduka|Sanskrit;Gab|Hindi")
sp("Sesbania grandiflora", "Agati", "Fabaceae", 8, "Deciduous", "Year-round", False,
   "Agasti: fast-growing tree with large edible flowers (native to south-east Asia)",
   "Tamil Nadu:C;Andhra Pradesh:C;West Bengal:O;Karnataka:O", "15 4", "Agasti|Sanskrit;Agathi|Tamil", intro=True)
sp("Flacourtia indica", "Governor's plum", "Salicaceae", 10, "Deciduous", "Feb-Apr", False,
   "Vikankata: thorny tree with small sour plums", "Karnataka:C;Maharashtra:C;Madhya Pradesh:O;Odisha:O;West Bengal:O", "3 4", "Vikankata|Sanskrit")
sp("Albizia odoratissima", "Black siris", "Fabaceae", 25, "Deciduous", "May-Jul", False,
   "Timber and shade tree of dry and moist deciduous forests", "Karnataka:C;Maharashtra:O;Madhya Pradesh:O;Odisha:O;Kerala:O", "3 2", "Kala siris|Hindi")
sp("Albizia procera", "White siris", "Fabaceae", 30, "Deciduous", "May-Jun", False,
   "Tall nitrogen-fixing tree of north Indian forests and riverbanks",
   "Madhya Pradesh:C;Uttar Pradesh:O;Odisha:C;Chhattisgarh:O;Jharkhand:O;Bihar:O", "3 13", "Safed siris|Hindi")

set_batch("Temple and avenue trees", "Compiled from general knowledge of planted trees; verify with Brandis, Indian Trees (1906), "
                                     "and local nursery or city tree lists")
sp("Couroupita guianensis", "Cannonball tree", "Lecythidaceae", 20, "Deciduous", "Year-round", False,
   "Temple tree whose odd flowers grow on the trunk (native to tropical America)",
   "Kerala:O:I;Karnataka:O:I;Tamil Nadu:O:I;West Bengal:O:I", "15", "Nagalinga|Kannada", intro=True)
sp("Plumeria rubra", "Temple tree", "Apocynaceae", 8, "Deciduous", "Mar-Oct", False,
   "Fragrant frangipani planted at temples and gardens (native to tropical America)",
   "Karnataka:C:I;Kerala:C:I;Tamil Nadu:C:I;West Bengal:C:I;Odisha:O:I", "15", "Champa|Hindi", intro=True)
sp("Peltophorum pterocarpum", "Copperpod", "Fabaceae", 20, "Deciduous", "Mar-Jun", False,
   "Yellow-flowered avenue tree from south-east Asia", "Karnataka:C:I;Kerala:C:I;Tamil Nadu:C:I;Maharashtra:O:I", "15", intro=True)
sp("Millingtonia hortensis", "Indian cork tree", "Bignoniaceae", 25, "Deciduous", "Oct-Dec", False,
   "Tall avenue tree with night-fragrant white flowers (native to Myanmar and Thailand)",
   "Karnataka:O:I;Tamil Nadu:O:I;Maharashtra:O:I;West Bengal:O:I", "15", "Akash neem|Hindi", intro=True)
sp("Ficus microcarpa", "Chinese banyan", "Moraceae", 20, "Evergreen", "Year-round", False,
   "Dense-crowned avenue fig from south-east Asia", "Karnataka:C:I;Kerala:C:I;Tamil Nadu:C:I;Maharashtra:O:I", "15", intro=True)
sp("Jacaranda mimosifolia", "Jacaranda", "Bignoniaceae", 15, "Deciduous", "Mar-May", False,
   "Blue-violet flowering avenue tree from South America", "Karnataka:C:I;Tamil Nadu:O:I;Maharashtra:O:I;Uttarakhand:O:I", "15", intro=True)
sp("Polyalthia longifolia", "False ashoka", "Annonaceae", 15, "Evergreen", "Mar-Apr", False,
   "Slender, drooping-leaved avenue tree planted across India", "Karnataka:C;Kerala:O;Tamil Nadu:C;Maharashtra:C;Delhi:C", "15 2", "Ashoka|Hindi")
sp("Kigelia africana", "Sausage tree", "Bignoniaceae", 18, "Deciduous", "Feb-Apr", False,
   "Large sausage-shaped fruits; planted in gardens (native to Africa)",
   "Karnataka:O:I;Tamil Nadu:O:I;Maharashtra:O:I;Delhi:O:I", "15", "Balam kheera|Hindi", intro=True)

# Sanskrit names of trees that already appear above or in data.sql: scientific name -> Sanskrit name
SANSKRIT_NAMES = {
    "Tectona grandis": "Saka", "Santalum album": "Chandana", "Pterocarpus santalinus": "Raktachandana",
    "Azadirachta indica": "Nimba", "Saraca asoca": "Ashoka", "Shorea robusta": "Shala", "Vateria indica": "Sarja",
    "Mangifera indica": "Amra", "Syzygium cumini": "Jambu", "Aquilaria malaccensis": "Agaru", "Cedrus deodara": "Devadaru",
    "Taxus wallichiana": "Talisapatra", "Commiphora wightii": "Guggulu", "Pinus roxburghii": "Sarala",
    "Ficus benghalensis": "Nyagrodha", "Ficus religiosa": "Ashvattha", "Ficus racemosa": "Udumbara",
    "Artocarpus heterophyllus": "Panasa", "Terminalia arjuna": "Arjuna", "Terminalia bellirica": "Vibhitaki",
    "Terminalia chebula": "Haritaki", "Cocos nucifera": "Narikela", "Borassus flabellifer": "Tala", "Areca catechu": "Puga",
    "Alstonia scholaris": "Saptaparna", "Holarrhena pubescens": "Kutaja", "Oroxylum indicum": "Shyonaka",
    "Cassia fistula": "Aragvadha", "Butea monosperma": "Palasha", "Dalbergia sissoo": "Shimshapa", "Albizia lebbeck": "Shirisha",
    "Vachellia nilotica": "Babbula", "Senegalia catechu": "Khadira", "Tamarindus indica": "Amlika",
    "Bauhinia variegata": "Kovidara", "Erythrina variegata": "Paribhadra", "Prosopis cineraria": "Shami",
    "Pterocarpus marsupium": "Vijayasara", "Melia azedarach": "Mahanimba", "Semecarpus anacardium": "Bhallataka",
    "Spondias pinnata": "Amrataka", "Boswellia serrata": "Shallaki", "Cinnamomum verum": "Tvak",
    "Cinnamomum camphora": "Karpura", "Careya arborea": "Kumbhi", "Aegle marmelos": "Bilva", "Limonia acidissima": "Kapittha",
    "Neolamarckia cadamba": "Kadamba", "Haldina cordifolia": "Haridru", "Madhuca longifolia": "Madhuka",
    "Mimusops elengi": "Bakula", "Phyllanthus emblica": "Amalaki", "Mallotus philippensis": "Kampillaka",
    "Putranjiva roxburghii": "Putrajiva", "Holoptelea integrifolia": "Chirabilva", "Bombax ceiba": "Shalmali",
    "Schleichera oleosa": "Kusumbha", "Nyctanthes arbor-tristis": "Parijata", "Gmelina arborea": "Gambhari",
    "Salvadora persica": "Pilu", "Cordia dichotoma": "Shleshmataka", "Moringa oleifera": "Shigru",
    "Alangium salviifolium": "Ankola", "Ziziphus mauritiana": "Badara", "Strychnos nux-vomica": "Kupilu",
    "Mesua ferrea": "Nagakesara", "Calophyllum inophyllum": "Punnaga", "Garcinia indica": "Vrikshamla",
    "Elaeocarpus ganitrus": "Rudraksha", "Magnolia champaca": "Champaka",
}

# Traditional (Ayurvedic) use: (scientific name, formulation, part used, source, note)
_DM = "Charaka and Sushruta Samhitas"
_PV = "Sushruta Samhita"
_MM = "Ayurvedic materia medica"
TRADITIONAL_USE = [
    ("Aegle marmelos", "Dashamoola", "Root bark", _DM, "Brihat Panchamula: one of the five large roots"),
    ("Premna serratifolia", "Dashamoola", "Root", _DM, "Brihat Panchamula: one of the five large roots"),
    ("Oroxylum indicum", "Dashamoola", "Root bark", _DM, "Brihat Panchamula: one of the five large roots"),
    ("Stereospermum chelonoides", "Dashamoola", "Root bark", _DM, "Brihat Panchamula: one of the five large roots"),
    ("Gmelina arborea", "Dashamoola", "Root", _DM, "Brihat Panchamula: one of the five large roots"),
    ("Phyllanthus emblica", "Triphala", "Fruit", _DM, "Amalaki, one of the three myrobalan fruits"),
    ("Terminalia bellirica", "Triphala", "Fruit", _DM, "Vibhitaki, one of the three myrobalan fruits"),
    ("Terminalia chebula", "Triphala", "Fruit", _DM, "Haritaki, one of the three myrobalan fruits"),
    ("Ficus benghalensis", "Panchavalkala", "Bark", _PV, "Nyagrodha, one of the five astringent barks"),
    ("Ficus racemosa", "Panchavalkala", "Bark", _PV, "Udumbara, one of the five astringent barks"),
    ("Ficus religiosa", "Panchavalkala", "Bark", _PV, "Ashvattha, one of the five astringent barks"),
    ("Ficus virens", "Panchavalkala", "Bark", _PV, "Plaksha, one of the five astringent barks"),
    ("Thespesia populnea", "Panchavalkala", "Bark", _PV, "Parisha, one of the five astringent barks"),
    ("Terminalia arjuna", "Single drug", "Bark", _MM, "Arjuna"),
    ("Saraca asoca", "Single drug", "Bark", _MM, "Ashoka"),
    ("Azadirachta indica", "Single drug", "Leaf and bark", _MM, "Nimba"),
    ("Santalum album", "Single drug", "Heartwood", _MM, "Chandana"),
    ("Pterocarpus santalinus", "Single drug", "Heartwood", _MM, "Raktachandana"),
    ("Commiphora wightii", "Single drug", "Gum resin", _MM, "Guggulu"),
    ("Cedrus deodara", "Single drug", "Heartwood", _MM, "Devadaru"),
    ("Taxus wallichiana", "Single drug", "Leaf", _MM, "Talisapatra"),
    ("Aquilaria malaccensis", "Single drug", "Heartwood", _MM, "Agaru"),
    ("Holarrhena pubescens", "Single drug", "Bark", _MM, "Kutaja"),
    ("Senegalia catechu", "Single drug", "Heartwood", _MM, "Khadira"),
    ("Pongamia pinnata", "Single drug", "Seed oil", _MM, "Karanja"),
    ("Albizia lebbeck", "Single drug", "Bark", _MM, "Shirisha"),
    ("Butea monosperma", "Single drug", "Seed", _MM, "Palasha"),
    ("Cassia fistula", "Single drug", "Fruit pulp", _MM, "Aragvadha"),
    ("Bauhinia variegata", "Single drug", "Bark", _MM, "Kovidara"),
    ("Pterocarpus marsupium", "Single drug", "Heartwood", _MM, "Vijayasara"),
    ("Limonia acidissima", "Single drug", "Fruit pulp", _MM, "Kapittha"),
    ("Madhuca longifolia", "Single drug", "Flower", _MM, "Madhuka"),
    ("Mesua ferrea", "Single drug", "Stamens", _MM, "Nagakesara"),
    ("Symplocos racemosa", "Single drug", "Bark", _MM, "Lodhra"),
    ("Cinnamomum tamala", "Single drug", "Leaf", _MM, "Tejapatra"),
    ("Cinnamomum verum", "Single drug", "Bark", _MM, "Tvak"),
    ("Boswellia serrata", "Single drug", "Gum resin", _MM, "Shallaki"),
    ("Semecarpus anacardium", "Single drug", "Fruit", _MM, "Bhallataka, used after traditional purification"),
    ("Alstonia scholaris", "Single drug", "Bark", _MM, "Saptaparna"),
    ("Mimusops elengi", "Single drug", "Bark", _MM, "Bakula"),
    ("Neolamarckia cadamba", "Single drug", "Bark", _MM, "Kadamba"),
    ("Cordia dichotoma", "Single drug", "Fruit", _MM, "Shleshmataka"),
    ("Moringa oleifera", "Single drug", "Seed and leaf", _MM, "Shigru"),
    ("Crateva magna", "Single drug", "Bark", _MM, "Varuna"),
    ("Myrica esculenta", "Single drug", "Bark", _MM, "Katphala"),
    ("Tecomella undulata", "Single drug", "Bark", _MM, "Rohitaka"),
    ("Syzygium cumini", "Single drug", "Seed and bark", _MM, "Jambu"),
    ("Mangifera indica", "Single drug", "Seed kernel and bark", _MM, "Amra"),
    ("Zanthoxylum armatum", "Single drug", "Fruit", _MM, "Tumburu"),
    ("Myristica fragrans", "Single drug", "Seed", _MM, "Jatiphala"),
    ("Syzygium aromaticum", "Single drug", "Flower bud", _MM, "Lavanga"),
    ("Punica granatum", "Single drug", "Fruit rind", _MM, "Dadima"),
    ("Citrus medica", "Single drug", "Fruit", _MM, "Matulunga"),
    ("Murraya koenigii", "Single drug", "Leaf", _MM, "Kaidarya"),
    ("Tamarindus indica", "Single drug", "Fruit", _MM, "Amlika"),
    ("Mallotus philippensis", "Single drug", "Fruit powder", _MM, "Kampillaka"),
    ("Holoptelea integrifolia", "Single drug", "Bark", _MM, "Chirabilva"),
    ("Putranjiva roxburghii", "Single drug", "Seed", _MM, "Putrajiva"),
    ("Alangium salviifolium", "Single drug", "Root bark", _MM, "Ankola"),
    ("Dalbergia sissoo", "Single drug", "Heartwood and leaf", _MM, "Shimshapa"),
    ("Bombax ceiba", "Single drug", "Gum", _MM, "Shalmali"),
    ("Careya arborea", "Single drug", "Bark", _MM, "Kumbhi"),
    ("Melia azedarach", "Single drug", "Leaf and bark", _MM, "Mahanimba"),
    ("Ficus hispida", "Single drug", "Fruit and bark", _MM, "Kakodumbara"),
    ("Artocarpus lacucha", "Single drug", "Fruit and bark", _MM, "Lakucha"),
    ("Streblus asper", "Single drug", "Bark and twig", _MM, "Shakhotaka"),
    ("Morinda tinctoria", "Single drug", "Root bark and fruit", _MM, "Achuka"),
    ("Diospyros peregrina", "Single drug", "Fruit", _MM, "Tinduka"),
    ("Sesbania grandiflora", "Single drug", "Leaf and flower", _MM, "Agasti"),
    ("Flacourtia indica", "Single drug", "Fruit and bark", _MM, "Vikankata"),
    ("Balanites aegyptiaca", "Single drug", "Fruit kernel", _MM, "Ingudi"),
    ("Capparis decidua", "Single drug", "Root bark and fruit", _MM, "Karira"),
    ("Hydnocarpus pentandrus", "Single drug", "Seed oil", _MM, "Tuvaraka"),
]

# MongoDB seed additions: (scientific name, state, observer, date, lat, lon, girth_m, height_m, notes)
OBSERVATIONS = [
    ("Ficus benghalensis", "Karnataka", "Ananya Rao", "2026-07-12", 12.9507, 77.5848, 6.5, 24, "Old banyan near the glasshouse, dense aerial roots"),
    ("Ficus religiosa", "Uttar Pradesh", "Rohan Deshpande", "2026-03-18", 25.3176, 82.9739, 3.2, 22, "Temple peepal with ribbons tied around the trunk"),
    ("Cocos nucifera", "Kerala", "Meera Iyer", "2026-04-09", 9.9312, 76.2673, 0.9, 18, "Backwater coconut grove, many bunches"),
    ("Tamarindus indica", "Karnataka", "Vikram Hegde", "2026-04-22", 12.2958, 76.6394, 4.1, 20, "Roadside avenue tamarind, fruiting"),
    ("Terminalia arjuna", "Madhya Pradesh", "Aditya Reddy", "2026-06-05", 23.1815, 79.9864, 3.0, 26, "Riverbank arjun with buttressed trunk"),
    ("Bombax ceiba", "West Bengal", "Sneha Patil", "2026-02-14", 22.5726, 88.3639, 3.4, 28, "Full red bloom on a bare crown"),
    ("Avicennia marina", "Maharashtra", "Kavya Shetty", "2026-05-20", 19.0415, 72.8420, 0.6, 7, "Mangrove fringe in a creek, pneumatophores exposed"),
    ("Quercus leucotrichophora", "Uttarakhand", "Pooja Kamath", "2026-03-30", 29.3919, 79.4542, 2.4, 22, "Banj oak with lopped lower branches"),
    ("Pinus wallichiana", "Himachal Pradesh", "Rohan Deshpande", "2026-09-10", 31.1048, 77.1734, 2.8, 38, "Blue pine above Shimla, cones green"),
    ("Dillenia indica", "Assam", "Siddharth Bhat", "2026-05-27", 26.1445, 91.7362, 1.6, 12, "Large white flowers beside a pond"),
    ("Hopea parviflora", "Kerala", "Karthik Nair", "2026-02-18", 11.6854, 76.1320, 2.9, 34, "Tall tree near a stream in evergreen forest"),
    ("Garcinia indica", "Goa", "Arjun Menon", "2026-03-04", 15.4909, 73.8278, 1.1, 12, "Kokum fruits ripening, red-purple"),
    ("Butea monosperma", "Chhattisgarh", "Nandini Gowda", "2026-03-02", 21.2514, 81.6296, 1.2, 12, "Orange flowers on bare branches along a field"),
    ("Madhuca longifolia", "Jharkhand", "Aditya Reddy", "2026-03-25", 23.3441, 85.3096, 2.7, 18, "Mahua flowers collected below the tree at dawn"),
    ("Prosopis cineraria", "Rajasthan", "Divya Joshi", "2026-04-15", 26.2389, 73.0243, 1.4, 9, "Khejri in a farm field, lopped for fodder"),
    ("Alstonia scholaris", "Kerala", "Meera Iyer", "2026-11-08", 8.5241, 76.9366, 2.2, 28, "Flowering, strong fragrance at night"),
    ("Delonix regia", "Tamil Nadu", "Vikram Hegde", "2026-05-12", 13.0827, 80.2707, 2.0, 13, "Avenue gulmohar in full orange bloom"),
    ("Nyctanthes arbor-tristis", "West Bengal", "Sneha Patil", "2026-10-03", 22.9868, 88.4326, 0.4, 6, "Fallen orange-stalked flowers at the base at dawn"),
    ("Aegle marmelos", "Odisha", "Karthik Nair", "2026-06-17", 20.2961, 85.8245, 1.3, 11, "Bael near a temple, fruits green"),
    ("Phyllanthus emblica", "Telangana", "Kavya Shetty", "2026-12-01", 17.3850, 78.4867, 0.8, 9, "Amla heavy with fruit"),
    ("Casuarina equisetifolia", "Andaman and Nicobar Islands", "Siddharth Bhat", "2026-01-21", 11.6234, 92.7265, 1.0, 20, "Windbreak line behind the beach"),
    ("Mesua ferrea", "Tripura", "Pooja Kamath", "2026-04-12", 23.8315, 91.2868, 2.1, 25, "Ironwood with fragrant white flowers"),
    ("Betula utilis", "Himachal Pradesh", "Arjun Menon", "2026-07-02", 32.2396, 77.1887, 0.9, 9, "Birch stand near the treeline with peeling bark"),
    ("Moringa oleifera", "Tamil Nadu", "Divya Joshi", "2026-02-09", 10.7905, 78.7047, 0.5, 7, "Home-garden drumstick tree, pods ready"),
]

# (scientific name, state, year, month, phenophase, intensity)
SIGHTINGS = [
    ("Cassia fistula", "Kerala", 2026, "Apr", "Flowering", "Abundant"),
    ("Bombax ceiba", "Madhya Pradesh", 2026, "Feb", "Flowering", "Abundant"),
    ("Butea monosperma", "Chhattisgarh", 2026, "Mar", "Flowering", "Abundant"),
    ("Delonix regia", "Maharashtra", 2026, "May", "Flowering", "Abundant"),
    ("Madhuca longifolia", "Jharkhand", 2026, "Mar", "Flowering", "Abundant"),
    ("Tamarindus indica", "Karnataka", 2026, "Apr", "Fruiting", "Moderate"),
    ("Phyllanthus emblica", "Madhya Pradesh", 2026, "Dec", "Fruiting", "Abundant"),
    ("Aegle marmelos", "Odisha", 2026, "Jun", "Fruiting", "Moderate"),
    ("Prunus cerasoides", "Uttarakhand", 2026, "Nov", "Flowering", "Moderate"),
    ("Quercus leucotrichophora", "Uttarakhand", 2026, "Mar", "Flowering", "Moderate"),
    ("Betula utilis", "Himachal Pradesh", 2026, "Jun", "Flowering", "Sparse"),
    ("Terminalia arjuna", "Madhya Pradesh", 2026, "Jun", "Flowering", "Moderate"),
    ("Lagerstroemia speciosa", "Assam", 2026, "May", "Flowering", "Abundant"),
    ("Nyctanthes arbor-tristis", "West Bengal", 2026, "Oct", "Flowering", "Abundant"),
    ("Pongamia pinnata", "Karnataka", 2026, "Apr", "Flowering", "Moderate"),
    ("Alstonia scholaris", "Kerala", 2026, "Nov", "Flowering", "Moderate"),
    ("Schleichera oleosa", "Jharkhand", 2026, "Mar", "New leaves", "Moderate"),
    ("Artocarpus heterophyllus", "Kerala", 2026, "Mar", "Fruiting", "Abundant"),
    ("Mimusops elengi", "Tamil Nadu", 2026, "May", "Flowering", "Moderate"),
    ("Salix tetrasperma", "Uttarakhand", 2026, "Feb", "Flowering", "Sparse"),
    ("Garcinia indica", "Goa", 2026, "Mar", "Fruiting", "Abundant"),
    ("Magnolia champaca", "Assam", 2026, "Jul", "Flowering", "Moderate"),
    ("Terminalia bellirica", "Karnataka", 2026, "May", "Flowering", "Moderate"),
    ("Prosopis cineraria", "Rajasthan", 2026, "Apr", "Flowering", "Sparse"),
    ("Spathodea campanulata", "Kerala", 2026, "Jan", "Flowering", "Moderate"),
]
