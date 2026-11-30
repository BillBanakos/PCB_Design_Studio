"""
core/guides.py — Plain-language bilingual (EL / EN) "What You're Seeing" visual guides.

Explains in simple, intuitive terms:
  1. What every color, arrow, dot, and curve means on each of the 27 pages
  2. Dynamic descriptions that update whenever the user switches a dropdown selection
     (Load type, Topology, FDTD preset, Filter type, Guard trace, TDR fault, Stackup, etc.)
  3. Sidebar hover tooltips for every page in NAV
"""

from .i18n import tr

# Default per-page "What You're Seeing" plain-language guide (class_name -> (el, en))
PAGE_GUIDES = {
    "WaveElectronPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω:</b> διατομή PCB — η κυανή/πορτοκαλί λάμψη είναι το <b>κύμα E</b> στο διηλεκτρικό, "
        "οι κουκκίδες είναι <b>πραγματικά ηλεκτρόνια</b> (μόλις κουνιούνται!) και τα ⊙/⊗ είναι το <b>μαγνητικό πεδίο H</b>. "
        "<b>Μέση/Κάτω:</b> τάση V(z,t) και ρεύμα I(z,t) κατά μήκος της γραμμής.",
        "<b>What you see:</b> <b>Top:</b> PCB side view — cyan/amber glow is the <b>E-field wave</b> flying through the dielectric, "
        "dots are <b>copper electrons</b> (barely wiggling!), and ⊙/⊗ are the <b>H-field</b>. "
        "<b>Middle/Bottom:</b> Voltage V(z,t) and current I(z,t) along the trace.",
    ),
    "ReturnCurrentPage": (
        "<b>Τι βλέπεις:</b> <b>Αριστερά:</b> κάτοψη X-ray — η χάλκινη γραμμή είναι από πάνω (κυανές κουκκίδες = σήμα), "
        "ενώ η φωτεινή θερμική λωρίδα είναι το <b>ρεύμα επιστροφής στο GND από κάτω</b>. Σύρε τη συχνότητα από DC → GHz! "
        "<b>Δεξιά:</b> πόσο στενά «αγκαλιάζει» το ρεύμα επιστροφής κάτω από τη γραμμή.",
        "<b>What you see:</b> <b>Left:</b> Top-down X-ray — copper line on top (cyan dots = signal), while the glowing heatmap "
        "is the <b>return current flowing inside the bottom GND plane</b>. Sweep frequency DC → GHz! "
        "<b>Right:</b> How tightly return current hugs beneath the trace (3H rule).",
    ),
    "SkinEffectPage": (
        "<b>Τι βλέπεις:</b> <b>Αριστερά:</b> μεγεθυμένη διατομή του χαλκού σε μm — οι φωτεινές περιοχές δείχνουν <b>πού ρέει "
        "πραγματικά το ρεύμα</b> (στα GHz φεύγει από το κέντρο και μαζεύεται στην κάτω άκρη & στα «δόντια» τραχύτητας!). "
        "<b>Δεξιά:</b> το βάθος διείσδυσης δ πέφτει κάτω από το πάχος χαλκού και την τραχύτητα Rq.",
        "<b>What you see:</b> <b>Left:</b> Zoomed micrometer cross-section of copper — bright glow shows <b>where current actually flows</b> "
        "(at GHz it flees the core and crowds on the bottom face & roughness teeth!). "
        "<b>Right:</b> Skin depth δ shrinking below copper thickness and surface roughness Rq.",
    ),
    "MicrostripFieldPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω:</b> πραγματική 2D επίλυση πεδίου — η χάλκινη μπάρα είναι η γραμμή, οι <b>κυανές γραμμές με βέλη</b> "
        "είναι το ηλεκτρικό πεδίο E που «ξεχειλίζει» στον αέρα (κροσσοί), και οι διακεκομμένοι κύκλοι είναι οι βρόχοι H. "
        "<b>Κάτω:</b> ροζ = αιχμές φορτίου στις άκρες του χαλκού, πορτοκαλί = ρεύμα επιστροφής στο GND. Πέρασε το ποντίκι για μέτρηση!",
        "<b>What you see:</b> <b>Top:</b> Real 2D EM cross-section — copper bar is the trace, <b>cyan arrows</b> are E-field lines "
        "bulging into air (fringing!), and dashed rings are H-field loops. "
        "<b>Bottom:</b> Pink = charge crowding on copper corners; orange = GND return current. Hover mouse to probe |E|!",
    ),
    "TopologiesPage": (
        "<b>Τι βλέπεις:</b> Πραγματική 2D διατομή ηλεκτρικού πεδίου (φωτεινό = ισχυρότερο |E|, κυανές γραμμές = κατεύθυνση E, "
        "γκρι μπάρες = επίπεδα γείωσης GND). Άλλαξε τοπολογία για να συγκρίνεις θωράκιση και κροσσούς αέρα!",
        "<b>What you see:</b> Real 2D electric-field cross-section (brighter glow = stronger |E|, cyan arrows = E direction, "
        "grey bars = GND planes). Switch topology above to compare air fringing, shielding, and differential modes!",
    ),
    "StackupPlannerPage": (
        "<b>Τι βλέπεις:</b> <b>Αριστερά:</b> οι στρώσεις του PCB από πάνω προς τα κάτω (πορτοκαλί = Signal, μπλε = GND, ροζ = Power, "
        "πράσινο = διηλεκτρικό). <b>Δεξιά:</b> το ακριβές πλάτος χαλκού για 50 Ω & 100 Ω διαφορικό σε κάθε στρώση (mm & mil).",
        "<b>What you see:</b> <b>Left:</b> Physical PCB layers top-to-bottom (orange = Signal, blue = GND, pink = Power, "
        "green = dielectric). <b>Right:</b> Exact 50 Ω single-ended & 100 Ω differential trace widths per layer (mm & mil).",
    ),
    "SubstrateShowdownPage": (
        "<b>Τι βλέπεις:</b> 4-πλή σύγκριση υλικών PCB: <b>Πάνω αριστερά:</b> πόσο σήμα φτάνει στην έξοδο (S₂₁, όσο πιο ψηλά τόσο καλύτερα). "
        "<b>Πάνω δεξιά:</b> πόσο χάνεται σε χαλκό vs διηλεκτρικό. <b>Κάτω δεξιά:</b> διάγραμμα ματιού PRBS (ανοιχτό = καθαρό σήμα, κλειστό = σφάλματα!).",
        "<b>What you see:</b> 4-way laminate showdown: <b>Top-Left:</b> Signal surviving to the receiver (S₂₁ — higher is better). "
        "<b>Top-Right:</b> Copper vs dielectric loss split. <b>Bottom-Right:</b> PRBS Eye Diagram (wide open = clean data; closing = bit errors!).",
    ),
    "TraceBendsPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω:</b> ζωντανό κύμα (κυανό/πορτοκαλί) μέσα σε χάλκινη στροφή — αριστερά η ΚΑΚΗ 90° (μέρος του κύματος "
        "γυρίζει πίσω!), δεξιά η ΚΑΛΗ κομμένη/καμπύλη στροφή. <b>Κάτω:</b> |S₁₁| ανάκλαση vs συχνότητα (χαμηλότερη καμπύλη = καλύτερη!).",
        "<b>What you see:</b> <b>Top:</b> Live wave packets (cyan/amber) turning a copper corner — Left = BAD 90° (watch reflection bounce back!), "
        "Right = GOOD mitered/curved bend. <b>Bottom:</b> Return loss |S₁₁| vs frequency (lower curve = less reflection!).",
    ),
    "SplitGroundPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω αριστερά:</b> η γραμμή περνά πάνω από μια <b>κυανή σχισμή στο GND</b> — δες το κύμα να «σπάει» και να "
        "διαρρέει πάνω-κάτω μέσα στη σχισμή (EMI!). <b>Πάνω δεξιά:</b> συνεχές GND (καθαρό κύμα). <b>Κάτω δεξιά:</b> το TDR εκτινάσσεται πάνω από 50 Ω στη σχισμή!",
        "<b>What you see:</b> <b>Top-Left:</b> Trace crossing a <b>cyan slot cut in the GND plane</b> — watch the wave slam into it and leak sideways (EMI!). "
        "<b>Top-Right:</b> Solid GND (clean wave). <b>Bottom-Right:</b> TDR impedance spikes far above 50 Ω right at the slot!",
    ),
    "TDRMismatchPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω:</b> κάτοψη της γραμμής (κίτρινο = λάθος πλάτος, μπλε pad = χωρητικότητα). <b>Μέση:</b> παλμογράφος TDR — "
        "ιδανικά επίπεδος στα 50 Ω (πράσινη ζώνη): <i>κάτω από 50 Ω = χωρητικότητα, πάνω από 50 Ω = αυτεπαγωγή/στενή γραμμή</i>. <b>Κάτω:</b> S₁₁/S₂₁.",
        "<b>What you see:</b> <b>Top:</b> Trace layout (yellow = mismatched width, blue pad = parasitic C). <b>Middle:</b> TDR scope — "
        "ideal is flat 50 Ω (green band): <i>dips DOWN = excess capacitance, spikes UP = narrow trace / inductance</i>. <b>Bottom:</b> S₁₁/S₂₁.",
    ),
    "SMALaunchPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω αριστερά:</b> κάτοψη connector SMA (χρυσό), φαρδύ pad & κυανό κενό GND (Void). <b>Πάνω δεξιά:</b> διατομή "
        "που δείχνει τα βέλη E να κατεβαίνουν από το L2 στο L3 GND όταν ανοίγεις το Void. <b>Κάτω αριστερά:</b> η βύθιση TDR ισιώνει στα 50 Ω!",
        "<b>What you see:</b> <b>Top-Left:</b> Top view of gold SMA connector, wide pad, flanking vias & cyan L2 GND Void. "
        "<b>Top-Right:</b> Side view showing E-arrows drop to L3 GND when you open the Void. <b>Bottom-Left:</b> TDR dip flattens to 50 Ω!",
    ),
    "ViaTransitionsPage": (
        "<b>Τι βλέπεις:</b> <b>Αριστερά:</b> τομή πλακέτας — κυανό = ενεργό via, <b>κόκκινο = αχρησιμοποίητο stub</b> που κρέμεται από κάτω, "
        "μπλε = GND return via. <b>Δεξιά:</b> η κόκκινη βουτιά στο S₂₁ είναι η παγίδα λ/4 του stub — σύρε το Backdrill για να εξαφανιστεί!",
        "<b>What you see:</b> <b>Left:</b> Board slice — cyan = active via barrel, <b>red = unused hanging stub</b>, blue = GND return via. "
        "<b>Right:</b> The deep plunge in S₂₁ is the λ/4 stub notch — drag Backdrill depth to erase the notch!",
    ),
    "CrosstalkPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω:</b> ζωντανό κύμα στη γραμμή Aggressor (κάτω) που διαρρέει μέσω πεδίου στη γειτονική Victim (πάνω). "
        "<b>Κάτω αριστερά:</b> θόρυβος NEXT (κοντά στην πηγή) & FEXT (στο τέλος της γραμμής) σε % του σήματος. <b>Κάτω δεξιά:</b> σύζευξη σε dB.",
        "<b>What you see:</b> <b>Top:</b> Live wave on Aggressor (bottom) leaking across the gap onto quiet Victim (top). "
        "<b>Bottom-Left:</b> Coupled NEXT (near-end) & FEXT (far-end) noise spikes in %. <b>Bottom-Right:</b> Coupling vs frequency (dB).",
    ),
    "MeanderSkewPage": (
        "<b>Τι βλέπεις:</b> <b>Αριστερά:</b> ζωντανός παλμός μέσα σε μαίανδρο — όταν τα σκέλη είναι πολύ κοντά, το κύμα «πηδάει» ευθεία απέναντι! "
        "<b>Δεξιά:</b> πράσινη διακεκομμένη = πότε <i>έπρεπε</i> να φτάσει το σήμα, κόκκινη = φτάνει <b>νωρίτερα</b> με σκαλοπάτι!",
        "<b>What you see:</b> <b>Left:</b> Live pulse inside a serpentine meander — when legs are too tight, the wave jumps straight across! "
        "<b>Right:</b> Green dashed = expected arrival time; red curve = arrives <b>early</b> with ugly stair-step distortion!",
    ),
    "DifferentialSkewEMIPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω αριστερά:</b> D⁺, D⁻ και η <b>κόκκινη αιχμή Common-Mode</b> που γεννιέται όταν δεν φτάνουν ταυτόχρονα. "
        "<b>Πάνω δεξιά:</b> το διαφορικό μάτι (PRBS Eye) κλείνει όσο αυξάνεται το skew. <b>Κάτω δεξιά:</b> ακτινοβολία EMI στα 3m vs όριο FCC (πορτοκαλί γραμμή)!",
        "<b>What you see:</b> <b>Top-Left:</b> D⁺, D⁻ and the <b>red Common-Mode glitch</b> created when they arrive out of sync. "
        "<b>Top-Right:</b> Differential PRBS Eye closing as skew grows. <b>Bottom-Right:</b> 3m EMI radiation vs FCC Class B limit (amber line)!",
    ),
    "DecouplingPDNPage": (
        "<b>Τι βλέπεις:</b> <b>Αριστερά:</b> απόσταση IC–πυκνωτή (το κόκκινο/πράσινο πλαίσιο είναι η επιφάνεια βρόχου L_mount). "
        "<b>Δεξιά:</b> εμπέδηση τροφοδοσίας |Z_PDN| (χαμηλότερα = καθαρότερη τροφοδοσία!) — οι κορυφές «Λ» είναι επικίνδυνοι αντι-συντονισμοί!",
        "<b>What you see:</b> <b>Left:</b> Physical IC-to-capacitor loop (shaded box = parasitic loop inductance L_mount). "
        "<b>Right:</b> Power impedance |Z_PDN| (lower = cleaner power!) — sharp upward peaks are parallel anti-resonances!",
    ),
    "ThermalIPCPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω αριστερά:</b> θερμικός χάρτης διατομής PCB (φωτεινό = πιο καυτό) — δες το GND plane από κάτω να απλώνει τη θερμότητα! "
        "<b>Πάνω δεξιά:</b> άνοδος ΔT vs ρεύμα. <b>Κάτω:</b> pad με ακτίνες Thermal Relief (εύκολη κόλληση) vs Solid Pour (μεγάλο ρεύμα).",
        "<b>What you see:</b> <b>Top-Left:</b> 2D PCB heat map (brighter = hotter) — watch the bottom GND plane act as a heat sink! "
        "<b>Top-Right:</b> Temperature rise ΔT vs current. <b>Bottom:</b> Thermal Relief spokes (easy soldering) vs Solid Pour (high current).",
    ),
    "RFFiltersPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω:</b> το πραγματικό χάλκινο σχέδιο του φίλτρου σε mm με το <b>ζωντανό κυανό κύμα τάσης</b> στη συχνότητα f_probe "
        "(περνάει στη ζώνη διέλευσης, σβήνει στη ζώνη αποκοπής!). <b>Κάτω:</b> απόκριση S₂₁ (κυανό) & S₁₁ (ροζ) — η πορτοκαλί γραμμή είναι η f_probe.",
        "<b>What you see:</b> <b>Top:</b> Physical copper filter pattern in mm with the <b>live cyan voltage wave</b> at f_probe "
        "(glides through passband, dies in stopband!). <b>Bottom:</b> Transmission S₂₁ (cyan) & reflection S₁₁ (pink); amber line = f_probe.",
    ),
    "SmithMicrostripPage": (
        "<b>Τι βλέπεις:</b> <b>Αριστερά:</b> διάγραμμα Smith — στόχος είναι να φέρεις τη ροζ κουκκίδα (φορτίο Z_L) στο <b>κέντρο (50 Ω, πράσινο)</b>. "
        "<b>Πάνω δεξιά:</b> οι ακριβείς διαστάσεις χαλκού (mm) για να το φτιάξεις σε PCB. <b>Κάτω δεξιά:</b> πόσο εύρος συχνοτήτων παραμένει προσαρμοσμένο!",
        "<b>What you see:</b> <b>Left:</b> Smith chart — goal is moving the pink dot (load Z_L) to the <b>green center (50 Ω)</b>. "
        "<b>Top-Right:</b> Exact physical copper dimensions (mm) to etch on your PCB. <b>Bottom-Right:</b> Usable matching bandwidth |S₁₁|.",
    ),
    "PlaneCavityPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω:</b> χάρτης τάσης |V(x,y)| ανάμεσα σε VCC & GND — οι φωτεινές κίτρινες περιοχές είναι <b>στάσιμα κύματα EMI</b>! "
        "Κάνε αριστερό κλικ για να ρίξεις stitching vias (κυανές τελείες) και δες το στάσιμο κύμα να σπάει. <b>Κάτω:</b> σύζευξη θορύβου |Z₂₁| μεταξύ IC 1 & IC 2.",
        "<b>What you see:</b> <b>Top:</b> Standing-wave voltage map |V(x,y)| between VCC & GND planes — bright yellow zones are <b>resonant EMI hot spots</b>! "
        "Left-click anywhere to drop stitching vias (cyan dots) and shatter them. <b>Bottom:</b> Noise coupling |Z₂₁| between IC 1 & IC 2.",
    ),
    "PCBSandboxPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω:</b> ζωντανός 2D προσομοιωτής Maxwell — πορτοκαλί = χαλκός, κυανή/πορτοκαλί λάμψη = κύμα Ez, "
        "φωτεινή κυανή λωρίδα = σχισμή GND, λευκά σημεία = GND vias. <b>Ζωγράφισε με το ποντίκι!</b> <b>Κάτω:</b> παλμογράφος αισθητήρων (probes).",
        "<b>What you see:</b> <b>Top:</b> Live 2D Maxwell FDTD board — orange = copper trace, cyan/amber glow = EM wave Ez, "
        "bright cyan strip = GND slot, white dots = GND vias. <b>Click & drag to paint!</b> <b>Bottom:</b> Virtual E-field scope probes.",
    ),
    "MeasurementPage": (
        "<b>Τι βλέπεις:</b> <b>Πάνω:</b> πραγματική μέτρηση VNA (κυανό |S₂₁|, ροζ |S₁₁|) vs το αναλυτικό μοντέλο PCB (πορτοκαλί διακεκομμένη). "
        "<b>Κάτω:</b> η κλίση της φάσης ∠S₂₁ αποκαλύπτει την πραγματική εr του υποστρώματος!",
        "<b>What you see:</b> <b>Top:</b> Measured VNA sweep (cyan |S₂₁|, pink |S₁₁|) overlaid with the fitted PCB model (amber dashed). "
        "<b>Bottom:</b> Unwrapped phase slope ∠S₂₁ directly reveals the board's true εr!",
    ),
    "GuidedLabsPage": (
        "<b>Τι βλέπεις:</b> Σχεδιαστική δοκιμασία με ζωντανό γράφημα στόχου. Σύρε τις παραμέτρους αριστερά μέχρι το γράφημα να "
        "πιάσει τις διακεκομμένες γραμμές προδιαγραφών και πάτα «Έλεγχος σχεδίασης»!",
        "<b>What you see:</b> Interactive design challenge with live spec lines (dashed). Adjust controls on the left until your "
        "curve meets every specification, then click 'Check design'!",
    ),
    "PredictRevealPage": (
        "<b>Τι βλέπεις:</b> Τέσσερα πιθανά γραφήματα (A–D) για το σενάριο πάνω. Διάλεξε ποιο πιστεύεις ότι είναι φυσικά σωστό — "
        "μετά την επιλογή αποκαλύπτεται το σωστό (πράσινο) και η ακριβής παρανόηση κάθε λάθους!",
        "<b>What you see:</b> Four candidate plots (A–D) for the prompt above. Pick the physically correct one before revealing — "
        "correct turns green and every wrong option explains the exact PCB myth behind it!",
    ),
    "DerivationPage": (
        "<b>Τι βλέπεις:</b> Βήμα-προς-βήμα μαθηματική παραγωγή σε LaTeX που ενημερώνεται ζωντανά με τις τιμές των sliders σου!",
        "<b>What you see:</b> Live step-by-step LaTeX formula derivation dynamically plugged with your exact slider numbers!",
    ),
    "ProblemGeneratorPage": (
        "<b>Τι βλέπεις:</b> Παραμετρική άσκηση εξετάσεων RF PCB — λύσε την, έλεγξε την απάντηση ή εξήγαγε σετ 1–200 θεμάτων σε Moodle XML / GIFT / PDF.",
        "<b>What you see:</b> Parameterized RF PCB exam problem — check your numeric answer, reveal step-by-step solution, or batch-export to Moodle XML / GIFT / PDF.",
    ),
    "QuizPage": (
        "<b>Τι βλέπεις:</b> Ερώτηση κατανόησης με 4 επιλογές — επίλεξε A–D για άμεση επεξήγηση της φυσικής πίσω από τη σωστή απάντηση.",
        "<b>What you see:</b> Concept check with 4 choices — pick A–D for instant physical feedback and score tracking.",
    ),
}

# Dynamic per-selection descriptions for key dropdowns (key -> (el, en))
WAVE_LOAD_GUIDES = {
    "matched": (
        "<b>Προσαρμοσμένο 50 Ω:</b> Όλη η ενέργεια απορροφάται στο φορτίο (Γ = 0) ⇒ καθαρό οδεύον κύμα προς τα δεξιά, καμία ανάκλαση, επίπεδη περιβάλλουσα |V|!",
        "<b>Matched 50 Ω Load:</b> 100% of wave energy is absorbed (Γ = 0) ⇒ pure traveling wave gliding right, zero reflection, flat |V| envelope!",
    ),
    "open": (
        "<b>Ανοιχτό Άκρο (Z_L = ∞):</b> Το ρεύμα I μηδενίζεται στο άκρο και η τάση V διπλασιάζεται (Γ = +1) ⇒ καθαρό <b>στάσιμο κύμα συντονισμού</b> με σταθερούς κόμβους!",
        "<b>Open Circuit (Z_L = ∞):</b> Current hits zero at the end while voltage doubles (Γ = +1) ⇒ pure <b>standing-wave resonance</b> with fixed nodes!",
    ),
    "short": (
        "<b>Βραχυκύκλωμα (Z_L = 0):</b> Η τάση μηδενίζεται στο άκρο και το κύμα ανακλάται <i>ανεστραμμένο</i> (Γ = −1) ⇒ μέγιστο ρεύμα στο άκρο!",
        "<b>Short Circuit (Z_L = 0):</b> Voltage is pinned to zero at the end and reflects <i>inverted</i> (Γ = −1) ⇒ maximum current at the load!",
    ),
    "low": (
        "<b>Χαμηλό Φορτίο (18 Ω):</b> Μερική ανεστραμμένη ανάκλαση (Γ = −0.47) ⇒ συνδυασμός οδεύοντος + στάσιμου κύματος (VSWR ≈ 2.8).",
        "<b>Low Load (18 Ω):</b> Partial inverted reflection (Γ = −0.47) ⇒ mix of traveling + standing wave (VSWR ≈ 2.8).",
    ),
    "high": (
        "<b>Υψηλό Φορτίο (150 Ω):</b> Μερική θετική ανάκλαση (Γ = +0.50) ⇒ κορυφή τάσης στο φορτίο (VSWR = 3.0).",
        "<b>High Load (150 Ω):</b> Partial positive reflection (Γ = +0.50) ⇒ voltage peak at the load (VSWR = 3.0).",
    ),
    "cap": (
        "<b>Χωρητικό Φορτίο (50 − j60 Ω):</b> Η χωρητικότητα μετατοπίζει τη φάση της ανάκλασης ⇒ δες τους κόμβους του στάσιμου κύματος να μετακινούνται!",
        "<b>Capacitive Load (50 − j60 Ω):</b> Capacitance shifts reflection phase ⇒ watch the standing-wave peaks shift along the trace!",
    ),
    "ind": (
        "<b>Επαγωγικό Φορτίο (50 + j60 Ω):</b> Η αυτεπαγωγή μετατοπίζει τη φάση αντίθετα από τον πυκνωτή ⇒ διαφορετική θέση μέγιστης τάσης!",
        "<b>Inductive Load (50 + j60 Ω):</b> Inductance shifts reflection phase opposite to a capacitor ⇒ voltage maxima move toward the load!",
    ),
}

TOPOLOGY_GUIDES = {
    "microstrip": (
        "<b>Microstrip:</b> Χάλκινη γραμμή στην επιφάνεια πάνω από 1 GND. Οι κυανές γραμμές E <b>ξεχειλίζουν στον αέρα</b> (κροσσοί) ⇒ ε_eff &lt; εr και εύκολη ακτινοβολία/crosstalk.",
        "<b>Microstrip:</b> Surface copper over 1 GND plane. Cyan E-field lines <b>fringe up into air</b> ⇒ ε_eff &lt; εr, faster wave, but exposed to crosstalk/EMI.",
    ),
    "stripline": (
        "<b>Stripline:</b> Θαμμένη γραμμή ανάμεσα σε <b>2 επίπεδα GND</b>. 0% πεδίο στον αέρα ⇒ καθαρό TEM (ε_eff = εr ακριβώς), τέλεια θωράκιση & μηδενικό FEXT!",
        "<b>Stripline:</b> Buried trace sandwiched between <b>2 GND planes</b>. 0% air fringing ⇒ pure TEM (ε_eff = εr exactly), total EMI shielding & zero FEXT!",
    ),
    "cpwg": (
        "<b>CPWG (Συνεπίπεδος):</b> Πλευρικά επίπεδα γείωσης δεξιά-αριστερά της γραμμής. Δες τις γραμμές E να τραβιούνται <b>οριζόντια</b> στα διάκενα G ⇒ εξαιρετική απομόνωση RF!",
        "<b>CPWG (Coplanar):</b> Side ground pours flank the trace. Watch E-field lines pull <b>horizontally</b> across gap G ⇒ great RF isolation & easy shunt grounding!",
    ),
    "diff_both": (
        "<b>Διαφορικό (Δίπλα-Δίπλα):</b> Αριστερά <b>Odd Mode (+1V/−1V)</b>: το πεδίο ενώνει τις 2 γραμμές (το πραγματικό σήμα!). Δεξιά <b>Even Mode (+1V/+1V)</b>: τα πεδία απωθούνται (μαύρο κενό στη μέση = common-mode EMI!).",
        "<b>Differential (Side-by-Side):</b> Left = <b>Odd Mode (+1V/−1V)</b> where E-fields bridge trace-to-trace (your real signal!). Right = <b>Even Mode (+1V/+1V)</b> where fields repel (dark null in center = common-mode EMI!).",
    ),
    "diff_odd": (
        "<b>Διαφορικό Odd Mode (+1V / −1V):</b> Αντίθετες τάσεις ⇒ οι κυανές γραμμές E γεφυρώνουν απευθείας τις δύο γραμμές με εικονική γείωση Φ=0 στη μέση (Z_diff = 2·Z_odd).",
        "<b>Differential Odd Mode (+1V / −1V):</b> Opposite voltages ⇒ cyan E-lines bridge directly trace-to-trace with a virtual Φ=0 plane in the center (Z_diff = 2·Z_odd).",
    ),
    "diff_even": (
        "<b>Διαφορικό Even Mode (+1V / +1V):</b> Ίδιες τάσεις ⇒ οι γραμμές «απωθούν» το πεδίο η μία της άλλης προς το GND κάτω (Z_comm = Z_even/2 — ο τρόπος που εκπέμπει EMI!).",
        "<b>Differential Even Mode (+1V / +1V):</b> Equal voltages ⇒ the two traces repel each other's E-field down to GND (Z_comm = Z_even/2 — the EMI radiating mode!).",
    ),
}

TDR_PRESET_GUIDES = {
    "neck": (
        "<b>Στένεμα BGA (78 Ω):</b> Το στενό τμήμα έχει μεγαλύτερη αυτεπαγωγή L ⇒ ο παλμογράφος TDR κάνει <b>ανηφορικό σκαλοπάτι</b> πάνω από τα 50 Ω!",
        "<b>BGA Neck-Down (78 Ω):</b> Narrower copper raises inductance L ⇒ TDR scope shows an <b>upward plateau</b> above 50 Ω!",
    ),
    "wide": (
        "<b>Πολύ Φαρδιά Γραμμή (30 Ω):</b> Πλεονάζουσα χωρητικότητα C προς GND ⇒ το TDR πέφτει σε <b>κατηφορική κοιλάδα</b> στα 30 Ω!",
        "<b>Too-Wide Trace (30 Ω):</b> Extra capacitance C to GND ⇒ TDR scope drops into a <b>downward trough</b> at 30 Ω!",
    ),
    "pad": (
        "<b>Μεγάλο SMD Pad (0.8 pF):</b> Τοπική χωρητική ασυνέχεια ⇒ απότομη <b>αρνητική βύθιση</b> στο x=28 mm! Δοκίμασε αργό t_r για να δεις πότε εξαφανίζεται.",
        "<b>Oversized SMD Pad (0.8 pF):</b> Localized shunt capacitance ⇒ sharp <b>downward capacitive dip</b> at x=28 mm! Drag t_r slower to watch it fade.",
    ),
    "bond": (
        "<b>Μακρύ Lead / Επαγωγή (2 nH):</b> Σειριακή αυτεπαγωγή ⇒ απότομη <b>θετική αιχμή</b> πάνω από 50 Ω στο x=28 mm!",
        "<b>Long Lead / Inductance (2 nH):</b> Localized series inductance ⇒ sharp <b>upward inductive spike</b> above 50 Ω at x=28 mm!",
    ),
    "open": (
        "<b>Ανοιχτό Άκρο (Χωρίς Τερματισμό):</b> Στο τέλος της γραμμής το TDR εκτινάσσεται στο άπειρο (Γ = +1, ολική ανάκλαση)!",
        "<b>Unterminated Open Load:</b> At the far end of the trace, TDR shoots vertically toward ∞ Ω (Γ = +1, 100% reflection)!",
    ),
}

FILTER_GUIDES = {
    "stepped_lpf": (
        "<b>Stepped-Z LPF:</b> Τα φαρδιά μπλε κομμάτια λειτουργούν ως <b>πυκνωτές</b> και τα στενά πορτοκαλί ως <b>πηνία</b> — περνάει χαμηλές συχνότητες και κόβει πάνω από f_c!",
        "<b>Stepped-Z LPF:</b> Wide blue pads act as <b>shunt capacitors</b> and narrow amber necks act as <b>series inductors</b> — passes low frequencies and blocks above f_c!",
    ),
    "coupled_bpf": (
        "<b>Coupled-Line / Hairpin BPF:</b> Παράλληλα τμήματα λg/4 συζευγνύουν ενέργεια ΜΟΝΟ γύρω από τη f₀ (δες το κυανό κύμα να περνάει στη f₀ και να σβήνει αλλού!).",
        "<b>Coupled-Line / Hairpin BPF:</b> Parallel λg/4 sections couple energy ONLY inside the passband near f₀ (sweep f_probe to watch the cyan wave pass or die!).",
    ),
    "stub_notch": (
        "<b>Παγίδα λ/4 Open Stub:</b> Στη f₀ το ανοιχτό πλευρικό stub (ροζ) γίνεται βραχυκύκλωμα ⇒ ανακλά το 100% του κύματος πίσω (βαθύ notch στο S₂₁)!",
        "<b>λ/4 Open Stub Notch:</b> At f₀ the pink side stub transforms open→short ⇒ reflects 100% of the wave back, carving a razor-sharp notch in S₂₁!",
    ),
    "halfwave_res": (
        "<b>Συντονιστής λ/2:</b> Το απομονωμένο κυανό τμήμα χαλκού συντονίζει σαν «χορδή κιθάρας» στις f₀, 2f₀, 3f₀ — μόνο εκεί περνάει ενέργεια μέσα από τα διάκενα!",
        "<b>Half-Wave λ/2 Resonator:</b> The isolated cyan copper strip rings like a guitar string at f₀, 2f₀, 3f₀ — energy only tunnels across the gaps at resonance!",
    ),
}

FDTD_PRESET_GUIDES = {
    "straight": (
        "<b>Ευθεία 50 Ω:</b> Καθαρή διάδοση κύματος μέσα στον πορτοκαλί χαλκό χωρίς ανακλάσεις. Δοκίμασε να κόψεις μια σχισμή GND με το ποντίκι!",
        "<b>Straight 50 Ω Line:</b> Clean guided wave traveling inside the orange copper trace with zero reflection. Try slicing a GND slot across it with your mouse!",
    ),
    "bend_90": (
        "<b>Γωνία 90° (ΚΑΚΟ):</b> Η αιχμηρή εξωτερική γωνία δημιουργεί πλεονάζουσα χωρητικότητα — παρατήρησε την ανάκλαση που επιστρέφει προς τα αριστερά!",
        "<b>90° Sharp Bend (BAD):</b> The sharp outer corner adds excess capacitance — watch reflected ripples bounce back toward the source!",
    ),
    "bend_miter": (
        "<b>Γωνία 45° Mitered (ΚΑΛΟ):</b> Η κομμένη εξωτερική γωνία εξουδετερώνει την πλεονάζουσα χωρητικότητα ⇒ πολύ πιο καθαρή διέλευση!",
        "<b>45° Mitered Bend (GOOD):</b> Chamfering the outer corner cancels excess capacitance ⇒ much cleaner transmission around the turn!",
    ),
    "bend_curve": (
        "<b>Καμπύλη R=3W (ΚΑΛΟ):</b> Ομαλή αλλαγή κατεύθυνσης χωρίς απότομη ασυνέχεια ⇒ σχεδόν μηδενική ανάκλαση!",
        "<b>Curved Arc R=3W (GOOD):</b> Smooth gradual turn with no sharp discontinuity ⇒ nearly reflection-free!",
    ),
    "split_gnd": (
        "<b>Κομμένο GND (ΚΑΚΟ):</b> Η φωτεινή κυανή λωρίδα είναι σχισμή στο επίπεδο γείωσης — δες το κύμα να διαρρέει πλευρικά πάνω-κάτω (κεραία EMI)!",
        "<b>Split Ground Slot (BAD):</b> The bright cyan bar is a cut in the GND plane — watch the wave slam into it and pour sideways (slot-antenna EMI)!",
    ),
    "stub_notch": (
        "<b>Ανοιχτό Stub λ/4:</b> Μέρος του κύματος μπαίνει στο κάθετο stub, ανακλάται και επιστρέφει με αντίθετη φάση — ακυρώνοντας το σήμα προς την έξοδο!",
        "<b>Quarter-Wave Open Stub:</b> Wave energy enters the vertical stub, bounces back out of phase, and cancels the forward signal!",
    ),
    "crosstalk": (
        "<b>Crosstalk:</b> Μόνο η κάτω γραμμή οδηγείται (Aggressor) — δες τη λάμψη του πεδίου να πηδάει το διάκενο και να δημιουργεί κύμα στην πάνω γραμμή (Victim)!",
        "<b>Coupled Crosstalk:</b> Only the bottom trace is driven (Aggressor) — watch field energy leap across the gap and excite waves on the top Victim line!",
    ),
    "meander_tight": (
        "<b>Στενός Μαίανδρος:</b> Τα παράλληλα σκέλη είναι τόσο κοντά που μέρος του παλμού «πηδάει» απευθείας από σκέλος σε σκέλος αντί να κάνει όλο τον γύρο!",
        "<b>Tight Serpentine Meander:</b> Parallel legs are so close that pulse energy jumps straight across the gaps instead of following the full copper path!",
    ),
    "via_fence": (
        "<b>Via Fence (SIW/CPWG):</b> Οι λευκές κουκκίδες είναι γειωμένα stitching vias που εγκλωβίζουν το πεδίο μέσα στο κανάλι και κόβουν τις διαρροές!",
        "<b>Via Fence (SIW/CPWG):</b> The white dots are grounded stitching vias acting like metallic walls that confine the EM field and block leakage!",
    ),
    "width_step": (
        "<b>Βήμα Πλάτους (Ασυνέχεια Z₀):</b> Όταν ο χαλκός φαρδαίνει απότομα στη μέση (πτώση Z₀), μέρος του κύματος ανακλάται πίσω στην είσοδο!",
        "<b>Width Step (Z₀ Mismatch):</b> Where copper abruptly widens at center (Z₀ drops), part of the wave reflects straight back toward the source!",
    ),
}

# Short sidebar hover tooltips per page spec
SIDEBAR_TOOLTIPS = {
    "home_dashboard:HomeDashboardPage": ("Κλικ σε οποιοδήποτε μέρος της πλακέτας για να ανοίξεις το εργαστήριό του", "Click any feature on the RF PCB board to jump to its simulator"),
    "ch1_wave_electron:WaveElectronPage": ("Πώς ταξιδεύει το κύμα E×H στο διηλεκτρικό ενώ τα ηλεκτρόνια μόλις κινούνται", "How EM waves fly through dielectric while copper electrons barely drift"),
    "ch1_return_current:ReturnCurrentPage": ("Γιατί το ρεύμα επιστροφής στο GND κολλάει κάτω από τη γραμμή στα RF", "Why GND return current snaps directly beneath the trace at RF/high speed"),
    "ch1_skin_effect:SkinEffectPage": ("Επιδερμικό βάθος δ, proximity effect & απώλειες τραχύτητας χαλκού", "Skin depth δ, proximity crowding & copper foil roughness loss"),
    "ch2_microstrip_field:MicrostripFieldPage": ("Πραγματική 2D επίλυση πεδίου E/H, κροσσοί αέρα, solder mask & hover probe", "Real 2D Laplace E/H fields, air fringing, solder mask & hover probe"),
    "ch2_topologies:TopologiesPage": ("Σύγκριση Microstrip, Stripline, CPWG και Διαφορικού (Odd vs Even Mode)", "Compare Microstrip, Stripline, CPWG & Differential Odd vs Even Mode"),
    "ch2_stackup_planner:StackupPlannerPage": ("Πραγματικά fab stackups 2/4/6/8 στρώσεων, πλάτη 50Ω/100Ω & έλεγχος DRC", "Real 2/4/6/8-layer fab stackups, 50Ω/100Ω widths (mm/mil) & DRC audit"),
    "ch2_substrates:SubstrateShowdownPage": ("FR-4 vs Rogers vs Alumina έως 40 GHz + πραγματικό PRBS Eye Diagram", "FR-4 vs Rogers vs Alumina to 40 GHz + live PRBS Eye Diagram"),
    "ch3_bends:TraceBendsPage": ("Ζωντανό 2D FDTD 60 FPS: αιχμηρή 90° vs 45° mitered vs καμπύλη", "Live 60 FPS 2D FDTD: sharp 90° bend vs 45° mitered vs curved arc"),
    "ch3_split_ground:SplitGroundPage": ("Το #1 λάθος PCB: ρεύμα επιστροφής σε σχισμή GND, TDR αιχμή & EMI", "The #1 killer PCB mistake: split GND slot leakage, TDR spike & EMI"),
    "ch3_tdr_mismatch:TDRMismatchPage": ("Μάθε να διαβάζεις βυθίσεις (C) και αιχμές (L) στον παλμογράφο TDR", "Learn to read capacitive dips & inductive spikes on a TDR scope"),
    "ch3_sma_launch:SMALaunchPage": ("Κόψιμο Layer-2 GND Void κάτω από φαρδύ SMA pad για 50 Ω έως 25 GHz", "Cut a Layer-2 GND void under wide SMA pads for flat 50 Ω to 25 GHz"),
    "ch3_vias:ViaTransitionsPage": ("Παγίδα λ/4 από αχρησιμοποίητο via stub, Backdrilling, Antipad & Return Via", "Quarter-wave via stub notch killer, Backdrilling, Antipad & Return Via"),
    "ch3_crosstalk:CrosstalkPage": ("Ζωντανή σύζευξη NEXT/FEXT, Stripline vs Microstrip & floating vs stitched guard", "Live NEXT/FEXT coupling, Stripline vs Microstrip & floating vs stitched guard"),
    "ch3_meander_skew:MeanderSkewPage": ("Πώς ένας πολύ στενός μαίανδρος «κόβει δρόμο» και χαλάει το timing", "How tight serpentine meanders shortcut across gaps and ruin timing"),
    "ch3_diff_emi:DifferentialSkewEMIPage": ("Skew, υαλούφασμα FR-4, PRBS Eye & ακτινοβολία EMI vs όρια FCC", "Intra-pair skew, FR-4 glass weave, PRBS Eye & 3m FCC Class B EMI"),
    "ch3_decoupling:DecouplingPDNPage": ("Γιατί αποτυγχάνει ένας πυκνωτής μακριά από το IC (L_mount & anti-resonance)", "Why far decoupling caps turn into inductors (L_mount & anti-resonance)"),
    "ch3_thermal_ipc:ThermalIPCPage": ("Θέρμανση χαλκού IPC-2152, ψύξη από GND plane & Thermal Relief spokes", "IPC-2152 trace heating, GND heat-sinking & Thermal Relief spokes"),
    "ch4_rf_filters:RFFiltersPage": ("Φίλτρα & συντονιστές μικροταινίας με ζωντανό κύμα τάσης στη f_probe", "Microstrip RF filters & resonators with animated wave at f_probe"),
    "ch4_smith_microstrip:SmithMicrostripPage": ("Διάγραμμα Smith + φυσικές διαστάσεις stub / λ/4 σε mm στο PCB", "Smith chart matching + exact physical PCB stub / λ/4 copper dimensions"),
    "ch4_plane_cavity:PlaneCavityPage": ("Κλικ στην πλακέτα για stitching vias & καταστολή στάσιμων κυμάτων TM_mn", "Click anywhere to drop stitching vias & shatter TM_mn plane resonances"),
    "ch4_pcb_sandbox:PCBSandboxPage": ("Ζωγράφισε χαλκό, σχισμές & vias με το ποντίκι στα 60 FPS!", "Paint copper, GND slots & vias live with your mouse at 60 FPS!"),
    "ch4_measurement:MeasurementPage": ("Φόρτωση VNA .s1p/.s2p & αυτόματη εξαγωγή εr, tanδ, τραχύτητας", "Load VNA .s1p/.s2p files & auto-extract real substrate εr and tanδ"),
    "labs:GuidedLabsPage": ("6 αυτο-διορθούμενα σχεδιαστικά εργαστήρια PCB με υποδείξεις", "6 auto-graded PCB design labs with progressive hints"),
    "predict:PredictRevealPage": ("Πρόβλεψε το σωστό γράφημα πριν δεις — κατάρριψη κλασικών μύθων PCB", "Predict the right plot first — busts classic PCB misconceptions"),
    "derivation:DerivationPage": ("Βήμα-προς-βήμα εξισώσεις RF PCB σε LaTeX με ζωντανά νούμερα", "Dynamic step-by-step RF PCB equations in LaTeX"),
    "problems_page:ProblemGeneratorPage": ("Γεννήτρια ασκήσεων RF PCB με εξαγωγή σε Moodle XML, GIFT & PDF", "Parameterized exam problem generator with Moodle XML / GIFT / PDF export"),
    "quiz:QuizPage": ("10 ερωτήσεις πολλαπλής επιλογής με άμεση επεξήγηση φυσικής", "10 interactive RF PCB concept questions with instant explanations"),
}


# Dynamic per-selection guides for Stackup Planner, Smith Matching, VNA Demos, FDTD Brushes
STACKUP_GUIDES = {
    "jlc_4l_7628": (
        "<b>JLCPCB 4-Layer 7628 (Τυπικό):</b> Καθαρό 4-layer (L1-GND-PWR-L4) με prepreg 0.21 mm — 50 Ω γραμμή ≈ 0.38 mm (15 mil), ιδανικό για γενικά RF & MCU boards.",
        "<b>JLCPCB 4-Layer 7628 (Standard):</b> Clean L1-GND-PWR-L4 stackup with 0.21 mm prepreg — 50 Ω trace ≈ 0.38 mm (15 mil), great for general RF & digital boards.",
    ),
    "jlc_4l_3313": (
        "<b>JLCPCB 4-Layer 3313 (RF-Friendly):</b> Λεπτό prepreg 0.10 mm ⇒ πολύ λεπτή 50 Ω γραμμή (~0.19 mm / 7.5 mil) που χωράει εύκολα σε BGA/QFN pins, με διπλό GND!",
        "<b>JLCPCB 4-Layer 3313 (RF-Friendly):</b> Thin 0.10 mm prepreg ⇒ slim 50 Ω trace (~0.19 mm / 7.5 mil) that fits right into QFN/BGA pins, with dual GND reference!",
    ),
    "osh_4l_fr408": (
        "<b>OSH Park FR408HR:</b> Χαμηλότερες απώλειες από κλασικό FR-4 (tanδ=0.009 vs 0.020) και εr=3.68 ⇒ καθαρότερο σήμα 5–12 GHz!",
        "<b>OSH Park FR408HR:</b> Half the dielectric loss of standard FR-4 (tanδ=0.009 vs 0.020) and εr=3.68 ⇒ much cleaner 5–12 GHz RF/high-speed traces!",
    ),
    "rogers_2l_20mil": (
        "<b>Rogers RO4350B 2-Layer (20 mil):</b> Κλασική κεραία/RF πλακέτα (h=0.508 mm, tanδ=0.0037) — φαρδιά 50 Ω γραμμή (~1.1 mm) με ελάχιστες απώλειες έως 24+ GHz!",
        "<b>Rogers RO4350B 2-Layer (20 mil):</b> Classic RF/antenna board (h=0.508 mm, tanδ=0.0037) — sturdy 1.1 mm 50 Ω microstrip with ultra-low loss past 24 GHz!",
    ),
    "bad_4l_sig_sig": (
        "<b>⚠ ΠΑΓΙΔΑ 4-Layer (SIG-SIG-PWR-GND):</b> Δες το κόκκινο σφάλμα DRC! L1 & L2 είναι <b>διπλανές χωρίς GND ανάμεσα</b> ⇒ τεράστιο crosstalk & η L1 βλέπει h=1.3 mm (παράλογα φαρδιά 50 Ω γραμμή)!",
        "<b>⚠ BAD 4-Layer Trap (SIG-SIG-PWR-GND):</b> Look at the red DRC alert! L1 & L2 are <b>adjacent with NO GND plane between them</b> ⇒ massive broadside crosstalk & absurdly wide 50 Ω traces!",
    ),
    "rf_6l_hybrid": (
        "<b>6-Layer RF Hybrid:</b> Εξωτερικά στρώματα Rogers RO4350B για RF + εσωτερικό θωρακισμένο Stripline (L3) + σφιχτό ζεύγος GND/PWR (0.12 mm) για καθαρή τροφοδοσία!",
        "<b>6-Layer RF Hybrid:</b> Outer Rogers RO4350B RF layers + fully shielded inner Stripline (L3) + tight 0.12 mm GND/PWR plane pair for quiet PDN!",
    ),
    "hs_8l_megtron6": (
        "<b>8-Layer Server / 25G SerDes (Megtron 6):</b> Ultra-low-loss διηλεκτρικό (tanδ=0.002), κάθε στρώση σήματος έχει αμέσως δίπλα GND — μηδέν σφάλματα DRC!",
        "<b>8-Layer Server / 25G SerDes (Megtron 6):</b> Ultra-low-loss laminate (tanδ=0.002) with every signal layer adjacent to solid GND — zero DRC violations!",
    ),
}

SMITH_METHOD_GUIDES = [
    (
        "<b>Ανοιχτό Stub (Open Shunt Stub):</b> Πορτοκαλί τόξο = μήκος d μέχρι τον κύκλο g=1, κυανό τόξο = πλευρικό ανοιχτό stub l που μηδενίζει το φανταστικό μέρος — <i>χωρίς ανάγκη για GND via!</i>",
        "<b>Microstrip Open Shunt Stub:</b> Amber arc = line length d rotating to the g=1 circle; cyan arc = open side stub l canceling susceptance — <i>no ground via needed!</i>",
    ),
    (
        "<b>Βραχυκυκλωμένο Stub (Shorted Stub):</b> Ίδια αρχή με το Open Stub, αλλά το άκρο του stub γειώνεται με <b>GND Via</b> (μπλε τελεία) — συχνά πιο κοντό μήκος χαλκού!",
        "<b>Microstrip Shorted Shunt Stub:</b> Same Smith trajectory, but the stub tip terminates in a <b>GND Via</b> (blue dot) — often giving a more compact copper stub!",
    ),
    (
        "<b>Μετασχηματιστής λg/4:</b> Ένα τμήμα χαλκού μήκους λg/4 με εμπέδηση Z_q = √(50·R_L) μετατρέπει ομαλά ένα πραγματικό φορτίο R_L στα 50 Ω (κυανό τόξο στο Smith chart)!",
        "<b>λg/4 Microstrip Transformer:</b> A single quarter-wave copper section of Z_q = √(50·R_L) transforms a real load R_L right into the 50 Ω center (cyan arc on Smith chart)!",
    ),
    (
        "<b>Διακριτό SMD L-Δίκτυο:</b> Δύο 0402 εξαρτήματα (πηνίο L + πυκνωτής C) φέρνουν το φορτίο στα 50 Ω σε 2 βήματα (πορτοκαλί → κυανό) — πολύ μικρότερο από stub κάτω από 2 GHz!",
        "<b>Lumped SMD L-Network:</b> Just two 0402 parts (inductor L + capacitor C) step Z_L straight to 50 Ω (amber → cyan) — far smaller than microstrip stubs below 2 GHz!",
    ),
]

VNA_DEMO_GUIDES = [
    (
        "<b>Demo: Καθαρό Rogers RO4350B (8 cm):</b> Το |S₂₁| (κυανό) κατεβαίνει πολύ απαλά και το μοντέλο (πορτοκαλί) ταιριάζει τέλεια — χαμηλές απώλειες (tanδ ≈ 0.0037) και ευθεία φάση!",
        "<b>Demo: Clean Rogers RO4350B (8 cm):</b> Measured |S₂₁| (cyan) stays near 0 dB with a smooth slope and matches the fitted model (amber) — low loss (tanδ ≈ 0.0037) & linear phase!",
    ),
    (
        "<b>Demo: Απωλεστικό FR-4:</b> Δες το |S₂₁| να βυθίζεται απότομα με τη συχνότητα! Η αυτόματη προσαρμογή αποκαλύπτει την υψηλή διηλεκτρική απώλεια tanδ ≈ 0.020 & εr ≈ 4.4.",
        "<b>Demo: Lossy FR-4:</b> Watch |S₂₁| dive steeply across frequency! Auto-fit exposes high dielectric loss tanδ ≈ 0.020 & εr ≈ 4.4 from the magnitude and phase slope.",
    ),
    (
        "<b>Demo: Κακό Via Stub (Παγίδα λ/4!):</b> Η απότομη <b>βαθιά βουτιά (notch)</b> στο |S₂₁| ΔΕΝ είναι απώλεια υλικού — το μοντέλο γραμμής δεν την εξηγεί, προδίδοντας συντονισμό via stub!",
        "<b>Demo: Bad Via Stub (λ/4 Notch!):</b> That razor-sharp <b>plunge in |S₂₁|</b> is NOT laminate loss — the smooth trace model misses it completely, exposing a resonant via stub!",
    ),
]

FDTD_BRUSH_GUIDES = {
    "copper": ("Πινέλο: 🟠 Ζωγραφίζεις χαλκό (νέα γραμμή ή stub)", "Brush: 🟠 Painting copper trace / stub"),
    "slot": ("Πινέλο: 🔵 Κόβεις σχισμή στο GND plane (διαρροή EMI!)", "Brush: 🔵 Slicing a GND plane slot (watch EMI leak!)"),
    "via": ("Πινέλο: ⚪ Βάζεις γειωμένο GND stitching via (εμπόδιο πεδίου)", "Brush: ⚪ Dropping grounded GND stitching vias (shield wall)"),
    "erase": ("Πινέλο: ⬛ Σβήνεις χαλκό/σχισμές πίσω σε καθαρό υπόστρωμα", "Brush: ⬛ Erasing back to clean dielectric substrate"),
}


def strip_html(text):
    """Strip basic HTML tags for crisp plain-text tooltips."""
    import re
    return re.sub(r"<[^>]+>", "", text or "").replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


# ============================================================================
#  Per-Page "🧪 Try This" (30-second student experiments) & "🎛 Controls Guide"
# ============================================================================

PAGE_TRY_THIS = {
    "HomeDashboardPage": (
        "Πέρασε το ποντίκι πάνω από 3–4 μέρη της πλακέτας (π.χ. Κομμένο GND, Via Stubs, 90° Γωνία) και κάνε κλικ σε όποιο σου κινεί την περιέργεια — ή άνοιξε κάτω το 2D FDTD Sandbox για να ζωγραφίσεις κύματα!",
        "Hover over 3–4 board features (Split GND, Via Stubs, 90° Bend) and click one to launch its live simulator — or click the green bottom bar to paint live EM waves in the 2D FDTD Sandbox!",
    ),
    "WaveElectronPage": (
        "Άλλαξε το Φορτίο από <b>Matched 50 Ω</b> → <b>Open (∞)</b> και πάτα <b>Παλμός</b>: δες τον παλμό να χτυπά στο ανοιχτό άκρο, να διπλασιάζεται σε ύψος και να γυρίζει πίσω ενώ τα ηλεκτρόνια μόλις τρέμουν!",
        "Switch Load Z_L from <b>Matched 50 Ω</b> → <b>Open (∞)</b> and switch Excitation to <b>Gaussian Pulse</b>: watch the pulse slam into the open end, double in height, and bounce back while copper electrons barely wiggle!",
    ),
    "ReturnCurrentPage": (
        "Σύρε τη συχνότητα από <b>1 kHz</b> → <b>100 MHz</b>: παρατήρησε το ρεύμα επιστροφής στο GND να «μαζεύει» από όλη την πλακέτα σε ένα στενό μονοπάτι ακριβώς κάτω από τη γραμμή (κανόνας 3H)!",
        "Sweep frequency from <b>1 kHz</b> → <b>100 MHz</b>: watch the glowing GND return current collapse from spreading across the whole board into a tight ribbon right beneath the trace (3H rule)!",
    ),
    "SkinEffectPage": (
        "Ανεβάστε τη συχνότητα στα <b>10 GHz</b> και αλλάξτε την τραχύτητα από <i>Smooth</i> → <i>Standard ED</i>: δείτε το βάθος διείσδυσης δ (0.65 μm) να πέφτει ΚΑΤΩ από τα «δόντια» τραχύτητας και τις απώλειες να διπλασιάζονται!",
        "Drag frequency to <b>10 GHz</b> and switch roughness from <i>Smooth</i> → <i>Standard ED</i>: watch skin depth δ (0.65 μm) drop BELOW the copper roughness teeth and nearly double conductor loss!",
    ),
    "MicrostripFieldPage": (
        "Ενεργοποίησε τη <b>Μάσκα Συγκόλλησης (Solder Mask)</b> και δες το Z₀ να πέφτει ~2–3 Ω! Μετά άλλαξε τον χάρτη σε <b>Poynting S_z</b> και πέρασε το ποντίκι πάνω από τον αέρα vs διηλεκτρικό!",
        "Toggle <b>Solder Mask</b> ON and watch Z₀ drop by ~2–3 Ω! Then switch Heatmap to <b>Poynting S_z</b> and hover your mouse over air vs. substrate to see where signal energy actually travels!",
    ),
    "TopologiesPage": (
        "Ξεκίνα από <b>Differential (Side-by-Side)</b> και μίκρυνε το διάκενο G από 0.5 → 0.15 mm: δες το πεδίο στο Odd Mode να ενώνει τις 2 γραμμές και το Z_diff να πέφτει! Μετά γύρνα σε <b>Stripline</b> για 0% αέρα.",
        "Start in <b>Differential (Side-by-Side)</b> and shrink Gap G from 0.5 → 0.15 mm: watch Odd-mode lines lock trace-to-trace as Z_diff drops! Then switch to <b>Stripline</b> to see 0% air fringing.",
    ),
    "StackupPlannerPage": (
        "Διάλεξε το <b>✗ BAD 4-Layer (SIG-SIG-PWR-GND)</b> και δες τα κόκκινα σφάλματα DRC — μετά σύγκρινέ το με το <b>JLCPCB 3313</b> και δες πόσο λεπταίνει η γραμμή 50 Ω!",
        "Select <b>✗ BAD 4-Layer (SIG-SIG-PWR-GND)</b> to trigger the red DRC crosstalk alarm — then switch to <b>JLCPCB 3313</b> and see how cleanly the 50 Ω trace width shrinks!",
    ),
    "SubstrateShowdownPage": (
        "Σύρε το Bit Rate από <b>6 Gbps</b> → <b>24 Gbps</b> με L = 12 cm: δες το κόκκινο μάτι του FR-4 να <b>κλείνει τελείως</b> ενώ το κυανό μάτι του Rogers RO4350B μένει ορθάνοιχτο!",
        "Drag Bit Rate from <b>6 Gbps</b> → <b>24 Gbps</b> at L = 12 cm: watch the red FR-4 PRBS Eye <b>slam shut</b> while the cyan Rogers RO4350B eye stays wide open!",
    ),
    "TraceBendsPage": (
        "Δες τον παλμό να στρίβει αριστερά (90°) vs δεξιά (45° Miter) — μετά σύρε τη συχνότητα ελέγχου από <b>2 GHz</b> (αμελητέο!) στα <b>24 GHz</b> (έντονη ανάκλαση στην 90°!).",
        "Watch the pulse turn left (90°) vs. right (45° Miter) — then drag operating frequency from <b>2 GHz</b> (negligible!) up to <b>24 GHz</b> where the 90° bend actually hurts |S₁₁|!",
    ),
    "SplitGroundPage": (
        "Αύξησε το μήκος σχισμής από <b>5 mm</b> → <b>35 mm</b>: παρατήρησε το κύμα αριστερά να διαρρέει έντονα πάνω-κάτω και την αιχμή TDR κάτω δεξιά να εκτινάσσεται πάνω από 100 Ω!",
        "Drag Slot Length from <b>5 mm</b> → <b>35 mm</b>: watch the left FDTD wave pour sideways along the slot (EMI!) while the bottom-right TDR impedance rockets past 100 Ω!",
    ),
    "TDRMismatchPage": (
        "Διάλεξε <b>Oversized SMD Pad (0.8 pF)</b> και σύρε αργά το t_r από <b>30 ps</b> → <b>300 ps</b>: δες τη χωρητική βύθιση να <i>εξαφανίζεται</i> — γι' αυτό τα αργά σήματα συγχωρούν λάθη!",
        "Pick <b>Oversized SMD Pad (0.8 pF)</b> and drag rise time t_r from <b>30 ps</b> → <b>300 ps</b>: watch the capacitive dip <i>vanish</i> — proving why slow edges forgive layout flaws!",
    ),
    "SMALaunchPage": (
        "Πάτα <b>✗ BAD Launch</b> (0% Void → 22 Ω βύθιση!), μετά σύρε σιγά-σιγά το <b>Layer-2 GND Void</b> από 0% → 100% και δες τα κόκκινα βέλη να γίνονται κυανό και το TDR να ισιώνει στα 50 Ω!",
        "Click <b>✗ BAD Launch</b> (0% Void → 22 Ω dip!), then slowly drag <b>Layer-2 GND Void</b> from 0% → 100% and watch red E-arrows turn cyan to L3 GND as TDR flattens to 50 Ω!",
    ),
    "ViaTransitionsPage": (
        "Δες τη βαθιά κόκκινη βουτιά (notch) στο S₂₁ από το κόκκινο via stub — τώρα σύρε το <b>Backdrill</b> από 0% → 90% και δες το notch να σπρώχνεται έξω από τη ζώνη λειτουργίας!",
        "Spot the deep red S₂₁ plunge caused by the hanging red via stub — now drag <b>Backdrill</b> from 0% → 90% and watch the killer λ/4 notch slide cleanly out of band!",
    ),
    "CrosstalkPage": (
        "Αλλάξτε το Guard Trace από <i>Χωρίς</i> → <b>✗ Floating</b> (ο θόρυβος ανεβαίνει!) → <b>✓ Via-Stitched</b> (πέφτει!). Μετά αλλάξτε σε <b>Stripline</b> για να μηδενίσετε το FEXT!",
        "Switch Guard Trace from <i>None</i> → <b>✗ Floating</b> (crosstalk gets WORSE!) → <b>✓ Via-Stitched</b> (shielded!). Then switch to <b>Stripline</b> to watch FEXT drop straight to 0%!",
    ),
    "MeanderSkewPage": (
        "Σύρε το διάκενο S/W από <b>1.0×W</b> (βλέπεις τον παλμό να «πηδάει» ευθεία απέναντι και να φτάνει νωρίς!) → <b>3.5×W</b> και δες την κόκκινη καμπύλη να κουμπώνει πάνω στην πράσινη!",
        "Drag Spacing S/W from <b>1.0×W</b> (pulse jumps across legs and arrives early!) → <b>3.5×W</b> and watch the distorted red waveform snap cleanly onto the green target timing!",
    ),
    "DifferentialSkewEMIPage": (
        "Αύξησε το <b>Skew</b> από 0 → 40 ps: δες την κόκκινη αιχμή Common-Mode να μεγαλώνει, το PRBS μάτι να κλείνει, και την ακτινοβολία EMI να περνάει ΠΑΝΩ από το όριο FCC (πορτοκαλί γραμμή)!",
        "Drag <b>Skew</b> from 0 → 40 ps: watch the red Common-Mode glitch grow, the PRBS Eye close down, and 3m radiated EMI shoot ABOVE the amber FCC Class B limit!",
    ),
    "DecouplingPDNPage": (
        "Σύρε την απόσταση πυκνωτή από <b>1 mm</b> → <b>15 mm</b>: δες το πράσινο πλαίσιο βρόχου L_mount να μεγαλώνει και τη συχνότητα συντονισμού (SRF) να πέφτει, χαλώντας την τροφοδοσία στα 100+ MHz!",
        "Drag capacitor distance from <b>1 mm</b> → <b>15 mm</b>: watch the loop box L_mount grow and SRF drop, pushing |Z_PDN| far above the target impedance at 100+ MHz!",
    ),
    "ThermalIPCPage": (
        "Αύξησε το ρεύμα I στα <b>4 A</b> και ενεργοποίησε/απενεργοποίησε το <b>GND Plane από κάτω</b>: δες πόσους °C πέφτει η θερμοκρασία του χαλκού όταν υπάρχει χάλκινη ψύκτρα GND!",
        "Set current I to <b>4 A</b> and toggle the <b>Adjacent GND Plane</b> on/off: watch how dramatically the 2D PCB heat map cools down when a solid GND plane acts as a heat sink!",
    ),
    "RFFiltersPage": (
        "Διάλεξε <b>λ/4 Open Stub Notch</b> (f₀ = 2.45 GHz) και σύρε τη <b>f_probe</b> πάνω από τα 2.45 GHz: δες το ζωντανό κυανό κύμα να «σβήνει» στην έξοδο ακριβώς μέσα στην παγίδα!",
        "Select <b>λ/4 Open Stub Notch</b> (f₀ = 2.45 GHz) and sweep <b>f_probe</b> right onto 2.45 GHz: watch the live cyan voltage wave die at the output right inside the notch!",
    ),
    "SmithMicrostripPage": (
        "Αλλάξτε το φορτίο R_L/X_L και δοκιμάστε <b>Open Stub</b> vs <b>SMD L-Network</b>: παρατηρήστε στο κάτω δεξιά γράφημα ποια μέθοδος έχει φαρδύτερο εύρος ζώνης |S₁₁| &lt; −15 dB!",
        "Tweak load R_L/X_L and compare <b>Open Stub</b> vs. <b>SMD L-Network</b>: watch the bottom-right |S₁₁| plot to see which matching method gives wider bandwidth!",
    ),
    "PlaneCavityPage": (
        "Πάτα <b>αριστερό κλικ</b> ακριβώς πάνω στις φωτεινές κίτρινες κορυφές (hot spots) για να ρίξεις stitching vias — δες το στάσιμο κύμα EMI να καταρρέει και την κορυφή |Z₂₁| να πέφτει!",
        "<b>Left-click</b> directly on the bright yellow hot spots to drop stitching vias — watch the TM_mn standing wave shatter and the |Z₂₁| noise spike collapse!",
    ),
    "PCBSandboxPage": (
        "Διάλεξε <i>Ευθεία 50 Ω</i>, πινέλο <b>🔵 Σχισμή GND</b> και σύρε κάθετα πάνω στη γραμμή: δες το κύμα να εκρήγνυται πλευρικά! Μετά βάλε <b>⚪ Vias</b> για να το φράξεις!",
        "Pick <i>Straight 50 Ω</i>, select the <b>🔵 Cut GND Slot</b> brush, and drag vertically across the copper trace: watch the wave explode sideways! Then fence it in with <b>⚪ Vias</b>!",
    ),
    "MeasurementPage": (
        "Δοκίμασε και τα 3 demos (<b>Rogers → FR-4 → Bad Via Stub</b>) και πάτα <b>⚡ Auto-Fit</b>: δες πώς ξεχωρίζεις αμέσως απώλεια υλικού από γεωμετρικό σφάλμα via stub!",
        "Cycle through all 3 demos (<b>Rogers → FR-4 → Bad Via Stub</b>) and click <b>⚡ Auto-Fit</b>: see how a smooth laminate slope immediately differs from a sharp via-stub notch!",
    ),
    "GuidedLabsPage": (
        "Ξεκίνα από το <b>Lab 1</b>, διάβασε τις διακεκομμένες γραμμές στόχου, ρύθμισε τα sliders και πάτα <b>Έλεγχος σχεδίασης</b> — αν κολλήσεις, πάτα Υπόδειξη!",
        "Start at <b>Lab 1</b>, watch the dashed spec lines on the chart, adjust controls to pass every criterion, and click <b>Check design</b> (use Hint if stuck!).",
    ),
    "PredictRevealPage": (
        "Διάβασε την ερώτηση, διάλεξε το γράφημα A–D που <i>πιστεύεις</i> ότι είναι σωστό πριν πατήσεις αποκάλυψη — θα μάθεις πολύ γρηγορότερα όταν συγκρίνεις τη διαίσθησή σου!",
        "Read the prompt and pick plot A–D based on your intuition BEFORE revealing — predicting first locks the RF PCB physics in twice as fast!",
    ),
    "DerivationPage": (
        "Σύρε το πλάτος W ή το ύψος h ενώ κοιτάζεις τα βήματα LaTeX: δες κάθε ενδιάμεσο νούμερο (W/h, ε_eff, Z₀, δ) να ενημερώνεται ζωντανά μέσα στους τύπους!",
        "Drag trace width W or substrate height h while reading the LaTeX steps: watch every intermediate number (W/h, ε_eff, Z₀, δ) update live inside the equations!",
    ),
    "ProblemGeneratorPage": (
        "Πάτα <b>Νέα Άσκηση</b>, δοκίμασε να υπολογίσεις την απάντηση, έλεγξέ την με <b>Έλεγχος</b> και άνοιξε τη <b>Λύση</b> για να δεις όλα τα βήματα!",
        "Click <b>New Problem</b>, enter your calculated value, click <b>Check</b> for instant grading, and reveal the full worked solution!",
    ),
    "QuizPage": (
        "Απάντησε σε όλες τις 10 ερωτήσεις χωρίς βιασύνη — κάθε απάντηση εξηγεί αμέσως τη φυσική του PCB πίσω από το σωστό και το λάθος!",
        "Work through all 10 concept checks — every choice immediately explains the real-world PCB physics behind the right answer!",
    ),
}

HEADER_BUTTONS_GUIDE = (
    "<b>Εικονίδια επάνω:</b> <b>☰</b> Απόκρυψη μενού · <b>? Οδηγός</b> Αυτό το πλαίσιο · <b>🔍</b> Zoom/Pan γραφήματος · "
    "<b>↺</b> Επαναφορά · <b>🎓/⚡</b> Καθαρή προβολή Φοιτητή ή Pro (📌 Αναφορά, .s2p, mm/mil) · <b>☀/🌙</b> Θέμα · <b>Περάστε το ποντίκι πάνω από κάθε slider/κάρτα για επεξήγηση!</b>",
    "<b>Toolbar & Header Icons:</b> <b>☰</b> Toggle sidebar · <b>? Guide</b> This drawer · <b>🔍</b> Plot Zoom/Pan · "
    "<b>↺ Reset</b> Defaults · <b>🎓/⚡</b> Clean Student vs. Pro tools (📌 Pin Baseline, .s2p, mm/mil) · <b>☀/🌙</b> Dark/Light · <b>Hover over any slider, dropdown, or KPI chip for an instant explanation!</b>",
)

# ============================================================================
#  Auto Hover Tooltips for Every RF / PCB Control & KPI Metric Chip
#  Ordered list of (keyword_substrings_tuple, (el_tip, en_tip)) — first match wins!
# ============================================================================

PARAM_TOOLTIPS = [
    (("εr", "er:", "διηλεκτρικ"), (
        "Διηλεκτρική σταθερά εr του υποστρώματος: μεγαλύτερο εr επιβραδύνει το κύμα (v = c/√ε_eff), μικραίνει το λg και χαμηλώνει το Z₀.",
        "Relative permittivity εr of the PCB laminate: higher εr slows waves (v = c/√ε_eff), shrinks wavelength λg, and lowers Z₀.",
    )),
    (("tanδ", "tand", "loss tangent"), (
        "Συντελεστής απωλειών tanδ: μετρά πόση RF ενέργεια μετατρέπεται σε θερμότητα μέσα στο διηλεκτρικό (αυξάνεται γραμμικά με τη συχνότητα!).",
        "Dielectric loss tangent tanδ: measures how much RF energy turns into heat inside the laminate (grows linearly with frequency!).",
    )),
    (("υπόστρωμα", "substrate", "laminate"), (
        "Επιλέγει πραγματικό υλικό πλακέτας PCB (π.χ. FR-4, Rogers RO4350B, Megtron 6) με τις αληθινές του εr, tanδ και τυπικό πάχος h.",
        "Selects a real PCB laminate (e.g. FR-4, Rogers RO4350B, Megtron 6) with its true εr, loss tangent tanδ, and standard thickness h.",
    )),
    (("τραχύτητα", "roughness", "rq"), (
        "Τραχύτητα επιφάνειας χαλκού Rq (μm): στα GHz το βάθος διείσδυσης δ γίνεται μικρότερο από τα «δόντια» του χαλκού, αυξάνοντας δραστικά τις απώλειες!",
        "Copper foil RMS roughness Rq (μm): at GHz, skin depth δ shrinks below the foil's microscopic teeth, sharply increasing conductor loss!",
    )),
    (("πάχος χαλκού", "copper weight", "oz"), (
        "Πάχος χαλκού (1 oz = 35 μm, 0.5 oz = 17.5 μm): παχύτερος χαλκός αντέχει μεγαλύτερο ρεύμα και χαμηλώνει ελαφρώς το Z₀.",
        "Copper foil thickness (1 oz = 35 μm, 0.5 oz = 17.5 μm): thicker copper carries more current safely and slightly lowers Z₀.",
    )),
    (("συχνοτ", "freq", "f₀", "f_probe", "f_c"), (
        "Συχνότητα σήματος f (Hz / GHz): υψηλότερη συχνότητα = μικρότερο μήκος κύματος λg, μεγαλύτερες απώλειες και πιο έντονες ασυνέχειες!",
        "Signal frequency f (Hz / GHz): higher frequency shrinks wavelength λg, increases losses, and makes small PCB flaws electrically huge!",
    )),
    (("ύψος", "height", "prepreg", "h₁", "h₂", "h ("), (
        "Πάχος διηλεκτρικού h ανάμεσα στη γραμμή και το επίπεδο γείωσης GND: μικρότερο h απαιτεί πιο στενή γραμμή για 50 Ω και μειώνει το crosstalk!",
        "Dielectric thickness h between trace and GND plane: thinner h shrinks the 50 Ω trace width and tightly confines fields (less crosstalk!).",
    )),
    (("πλάτος", "width", "w:"), (
        "Πλάτος χάλκινης γραμμής W (mm): φαρδύτερη γραμμή αυξάνει τη χωρητικότητα C προς GND ⇒ ΧΑΜΗΛΩΝΕΙ τη χαρακτηριστική εμπέδηση Z₀!",
        "Copper trace width W (mm): wider copper raises capacitance C to GND ⇒ LOWERS characteristic impedance Z₀!",
    )),
    (("διάκενο", "gap", "spacing", "3w", "s / w", "s:"), (
        "Απόσταση/διάκενο S ή G ανάμεσα σε γειτονικούς αγωγούς: μεγαλύτερο διάκενο μειώνει δραστικά τη σύζευξη (κανόνας 3W) και αυξάνει το Z_diff!",
        "Edge-to-edge gap S or G between adjacent traces/grounds: wider spacing sharply cuts crosstalk (3W rule) and raises Z_diff!",
    )),
    (("μήκος", "length", "l:", "l₂", "taper"), (
        "Φυσικό μήκος L της γραμμής ή του τμήματος στο PCB (mm/cm): καθορίζει τη φάση, την καθυστέρηση και τη συνολική εξασθένηση.",
        "Physical trace or section length L on the PCB (mm/cm): sets propagation delay, electrical length (L/λg), and total loss.",
    )),
    (("χρόνος ανόδου", "rise time", "t_r"), (
        "Χρόνος ανόδου μετώπου t_r (ps): πιο γρήγορα μέτωπα περιέχουν υψηλότερες αρμονικές (~0.35/t_r), βλέπουν μικρότερες ατέλειες TDR και αυξάνουν crosstalk/EMI!",
        "Signal edge rise time t_r (ps): faster edges carry higher-frequency energy (~0.35/t_r), resolve tiny TDR bumps, and worsen crosstalk & EMI!",
    )),
    (("bit rate", "ρυθμός παλμού", "gbps"), (
        "Ρυθμός δεδομένων (Gbps): υψηλότερο bit rate σπρώχνει τη συχνότητα Nyquist ψηλότερα, κλείνοντας το διάγραμμα ματιού σε απωλεστικές πλακέτες!",
        "Serial data rate (Gbps): higher bit rate pushes Nyquist frequency higher, closing the PRBS Eye Diagram on lossy boards!",
    )),
    (("solder mask", "μάσκα"), (
        "Πράσινη προστατευτική μάσκα συγκόλλησης (εr≈3.3) πάνω από τον χαλκό: αντικαθιστά μέρος του αέρα ⇒ ανεβάζει το ε_eff και ρίχνει το Z₀ κατά 2–4 Ω!",
        "Green solder mask coating (εr≈3.3) over top copper: replaces air fringing ⇒ raises ε_eff and pulls microstrip Z₀ down by 2–4 Ω!",
    )),
    (("miter", "κοπή"), (
        "Ποσοστό κοπής 45° στην εξωτερική γωνία (M%): η βέλτιστη τιμή Douville–James ακυρώνει την πλεονάζουσα χωρητικότητα της στροφής!",
        "Outer corner 45° chamfer percentage (M%): the optimal Douville–James value cancels excess corner capacitance!",
    )),
    (("καμπύλ", "radius", "r/w"), (
        "Ακτίνα καμπύλης στροφής R/W: R ≥ 3W εξαλείφει σχεδόν τελείως τις ανακλάσεις ακόμα και σε mmWave συχνότητες!",
        "Curved bend radius R/W: R ≥ 3W gives a smooth, virtually reflection-free turn even at mmWave frequencies!",
    )),
    (("void", "κενό", "cutout"), (
        "Άνοιγμα κενού στο Layer-2 GND κάτω από το φαρδύ pad του SMA: κατεβάζει την αναφορά στο L3 GND ώστε το pad να ξαναγίνει 50 Ω!",
        "Layer-2 GND plane cutout beneath the wide SMA pad: drops the reference down to deeper L3 GND so the wide pad returns to 50 Ω!",
    )),
    (("backdrill", "διάτρηση", "stub"), (
        "Backdrilling (αφαίρεση αχρησιμοποίητου via stub): κόβει το τμήμα χαλκού που κρέμεται κάτω από τη στρώση σήματος, σβήνοντας την παγίδα λ/4!",
        "Backdrilling (removing unused via stub): drills out the hanging lower barrel so it stops acting like a λ/4 notch resonator!",
    )),
    (("antipad", "clearance"), (
        "Διάμετρος κενού (antipad) γύρω από το via στα επίπεδα GND: μεγαλύτερο antipad μειώνει την παρασιτική χωρητικότητα του via!",
        "Ground-plane clearance hole (antipad) around the signal via: larger antipad lowers excess via capacitance and softens the TDR dip!",
    )),
    (("via", "stitching"), (
        "Απόσταση ή τοποθέτηση γειωμένων GND return/stitching vias: κοντινά GND vias μικραίνουν τον βρόχο επιστροφής και θωρακίζουν το πεδίο!",
        "Grounded return/stitching via spacing: closer GND vias shrink return-current loop inductance and shield EM leakage!",
    )),
    (("skew", "υαλούφασμα", "weave"), (
        "Ενδοζευγική χρονική διαφορά (skew, ps) μεταξύ D⁺ και D⁻: μετατρέπει το καθαρό διαφορικό σήμα σε Common-Mode θόρυβο που ακτινοβολεί EMI!",
        "Intra-pair timing mismatch (skew, ps) between D⁺ and D⁻: converts clean differential energy into radiating Common-Mode EMI!",
    )),
    (("c_pad", "χωρητικ", "cap"), (
        "Παρασιτική χωρητικότητα (pF): δημιουργεί κατηφορική βύθιση κάτω από 50 Ω στον παλμογράφο TDR!",
        "Parasitic shunt capacitance (pF): creates a downward dip below 50 Ω on a TDR scope and reflects high frequencies!",
    )),
    (("l_series", "l_mount", "esl", "επαγωγ"), (
        "Παρασιτική αυτεπαγωγή (nH): προκαλεί ανηφορική αιχμή πάνω από 50 Ω στο TDR και μπλοκάρει τους πυκνωτές αποσύζευξης σε υψηλές συχνότητες!",
        "Parasitic inductance (nH): creates an upward spike above 50 Ω on TDR and turns decoupling capacitors inductive above SRF!",
    )),
    (("esr",), (
        "Ισοδύναμη σειριακή αντίσταση ESR (mΩ) πυκνωτή: χαμηλό ESR δίνει βαθιά βύθιση στο SRF, αλλά υπερβολικά χαμηλό ESR δημιουργεί οξείς αντι-συντονισμούς!",
        "Equivalent Series Resistance ESR (mΩ): lower ESR deepens the SRF null, while moderate ESR damps parallel anti-resonance peaks!",
    )),
    (("ρεύμα", "current", " i:"), (
        "Ρεύμα DC/RMS (A) που διαρρέει τον χαλκό: η θερμική ισχύς αυξάνεται με το τετράγωνο (P = I²·R) ⇒ απότομη άνοδος ΔT!",
        "Current I (A) flowing through the copper trace: Joule heating scales with I²·R ⇒ rapid temperature rise ΔT!",
    )),
    (("r_l", "x_l", "φορτίο", "load", "τερματισμ"), (
        "Σύνθετη εμπέδηση φορτίου Z_L = R_L + jX_L στο άκρο της γραμμής: αν Z_L ≠ 50 Ω, μέρος του κύματος ανακλάται πίσω (Γ ≠ 0)!",
        "Load impedance Z_L = R_L + jX_L at the far end: whenever Z_L ≠ 50 Ω, part of the wave reflects backward (Γ ≠ 0)!",
    )),
    (("πλέγμα", "mesh"), (
        "Πυκνότητα πλέγματος 2D πεπερασμένων διαφορών: Γρήγορο για ομαλό σύρσιμο sliders, Υψηλή Ανάλυση για εξαιρετική ακρίβεια!",
        "2D Laplace PDE grid resolution: Fast for snappy live slider dragging, High-Res for publication-grade field & Z₀ accuracy!",
    )),
    (("ταχύτητα", "speed", "βήματα"), (
        "Ρυθμός κίνησης της προσομοίωσης (βήματα ανά καρέ): αύξησέ το για πιο γρήγορη διάδοση κύματος ή χαμήλωσέ το για λεπτομερή παρατήρηση.",
        "Animation playback speed (steps per frame): raise to advance waves faster or lower for slow-motion inspection.",
    )),
    (("πινέλο", "brush", "ακτίνα πινέλου"), (
        "Εργαλείο ζωγραφικής με το ποντίκι πάνω στο 2D FDTD PCB (χαλκός, σχισμή GND, stitching via ή σβήστρα) και το μέγεθός του.",
        "Live mouse painting brush on the 2D FDTD board (copper trace, GND slot, stitching via, or eraser) and brush radius.",
    )),
    (("διέγερση", "excitation", "source mode"), (
        "Επιλογή πηγής: Συνεχές RF (CW) για στάσιμα κύματα & συντονισμούς, ή Παλμός (Gaussian Pulse) για να βλέπεις καθαρά τις ανακλάσεις στον χρόνο!",
        "Wave source type: CW RF reveals standing waves & resonances; Gaussian Pulse clearly separates forward waves from reflections!",
    )),
    (("τάξη", "order"), (
        "Τάξη φίλτρου N (αριθμός τμημάτων): μεγαλύτερη τάξη δίνει πιο απότομη αποκοπή (roll-off), αλλά μεγαλύτερο φυσικό μέγεθος στο PCB!",
        "Filter order N (number of sections): higher order carves a steeper stopband skirt at the cost of a longer PCB footprint!",
    )),
    (("εύρος ζώνης", "bw"), (
        "Κλασματικό εύρος ζώνης διέλευσης (% της f₀): στενότερο BW απαιτεί πιο χαλαρή σύζευξη (μεγαλύτερο διάκενο μεταξύ συντονιστών).",
        "Fractional passband bandwidth (% of f₀): narrower BW requires looser coupling (wider gaps between resonators).",
    )),
]

KPI_TOOLTIPS = [
    (("z_diff",), ("Διαφορική εμπέδηση ζεύγους (στόχος συνήθως 90 Ω USB ή 100 Ω PCIe/HDMI/Ethernet).", "Differential pair impedance (standard target: 90 Ω USB or 100 Ω PCIe/HDMI/Ethernet).")),
    (("z_comm",), ("Εμπέδηση κοινού τρόπου (Even Mode / 2) — σχετίζεται με θόρυβο Common-Mode & EMI.", "Common-mode impedance (Z_even / 2) — governs common-mode noise & EMI radiation.")),
    (("z₀", "z0", "z_pad", "tdr"), ("Χαρακτηριστική εμπέδηση (στόχος RF: 50 Ω) — απόκλιση προκαλεί ανάκλαση κύματος!", "Characteristic impedance (RF target: 50 Ω) — mismatch causes wave reflections!")),
    (("ε_eff", "ε_odd", "er"), ("Ενεργός διηλεκτρική σταθερά ε_eff: μέσος όρος υποστρώματος & αέρα που «βλέπει» το κύμα (καθορίζει την ταχύτητα v_p = c/√ε_eff).", "Effective permittivity ε_eff seen by the wave (mix of laminate & air; sets wave speed v_p = c/√ε_eff).")),
    (("s₁₁", "s11", "return"), ("Απώλεια επιστροφής |S₁₁| (dB): όσο πιο αρνητική τόσο καλύτερα (−20 dB = μόνο 1% ανακλάται, −10 dB = 10% ανακλάται!).", "Return loss |S₁₁| (dB): more negative is better (−20 dB = only 1% power reflected, −10 dB = 10% reflected!).")),
    (("s₂₁", "s21", "insert", "loss"), ("Απώλεια διέλευσης |S₂₁| (dB): πόσο σήμα φτάνει στον δέκτη (0 dB = 100% διέλευση, −3 dB = μισή ισχύς!).", "Insertion loss |S₂₁| (dB): how much signal reaches the receiver (0 dB = 100% through, −3 dB = half power lost!).")),
    (("next",), ("Near-End Crosstalk (NEXT): θόρυβος που επιστρέφει προς την πλευρά του πομπού στη γειτονική γραμμή Victim.", "Near-End Crosstalk (NEXT): coupled noise traveling backward toward the transmitter end of the Victim trace.")),
    (("fext",), ("Far-End Crosstalk (FEXT): αιχμή θορύβου που φτάνει στον δέκτη της Victim (0% σε καθαρό Stripline!).", "Far-End Crosstalk (FEXT): coupled noise spike hitting the far receiver on the Victim (0% in pure Stripline!).")),
    (("eye", "μάτι"), ("Άνοιγμα διαγράμματος ματιού PRBS (%): όσο μεγαλύτερο τόσο καθαρότερα διακρίνει ο δέκτης τα 0 και 1!", "PRBS Eye opening (%): wider opening means clean, low-BER digital reception!")),
    (("notch", "srf", "f_"), ("Συχνότητα συντονισμού / παγίδας — το σημείο όπου το stub ή ο πυκνωτής παρουσιάζει απότομη μεταβολή!", "Resonant / notch frequency — where the via stub, cavity, or capacitor creates a sharp spectral feature!")),
    (("drc", "verdict", "έλεγχ"), ("Αυτόματος μηχανικός έλεγχος σχεδίασης (PASS = εντός προδιαγραφών, WARN/FAIL = πρόβλημα SI/EMI!).", "Automated engineering pass/fail check (PASS = meets SI/RF targets, WARN/FAIL = layout hazard!).")),
    (("αέρ", "air"), ("Ποσοστό ενέργειας ηλεκτρικού πεδίου που ταξιδεύει στον αέρα (κροσσοί): 0% σε Stripline, ~10–25% σε Microstrip.", "Percentage of electric-field energy traveling in air (fringing): 0% in Stripline, ~10–25% in Microstrip.")),
    (("v_p",), ("Ταχύτητα φάσης ηλεκτρομαγνητικού κύματος v_p = c₀/√ε_eff (~1.5×10⁸ m/s σε FR-4/Rogers).", "EM wave phase velocity v_p = c₀/√ε_eff (~1.5×10⁸ m/s on typical PCB laminates).")),
    (("emi", "fcc", "cm"), ("Εκπεμπόμενο ηλεκτρικό πεδίο EMI στα 3m (dBμV/m) vs όριο FCC Class B.", "Radiated 3-meter EMI field strength (dBμV/m) compared against the FCC Class B compliance limit.")),
    (("δt", "temp", "θερμ"), ("Άνοδος θερμοκρασίας ΔT του χαλκού πάνω από το περιβάλλον (IPC-2152).", "Copper trace temperature rise ΔT above ambient air (IPC-2152 thermal model).")),
    (("coupl", "k"), ("Συντελεστής σύζευξης k μεταξύ των δύο γραμμών (υψηλότερο k = πιο σφιχτή αλληλεπίδραση).", "Coupling factor k between adjacent traces (higher k = tighter electromagnetic coupling).")),
    (("w", "width", "πλάτ", "spacing", "layer", "στρώσ"), ("Φυσική διάσταση PCB (mm / mil) — άλλαξε μονάδες mm↔mil από το μενού Pro.", "Physical PCB dimension (mm / mil) — switch mm↔mil anytime from the Pro toolbar.")),
]


def param_tooltip(label_text):
    """Return an automatic plain-language bilingual tooltip for any slider/combo/spinbox label."""
    low = (label_text or "").lower()
    for keys, (el, en) in PARAM_TOOLTIPS:
        if any(k in low for k in keys):
            return tr(el, en)
    return ""


def kpi_tooltip(title_text, value_text=""):
    """Return an automatic plain-language bilingual tooltip for any KPI telemetry card."""
    low = f"{title_text or ''} {value_text or ''}".lower()
    for keys, (el, en) in KPI_TOOLTIPS:
        if any(k in low for k in keys):
            return tr(el, en)
    return tr(
        "Ζωντανή μέτρηση τηλεμετρίας — αλλάζει αμέσως καθώς ρυθμίζετε τις παραμέτρους αριστερά.",
        "Live engineering telemetry readout — updates instantaneously as you adjust parameters on the left.",
    )


def page_guide(cls_name):
    g = PAGE_GUIDES.get(cls_name)
    return tr(*g) if g else ""


def page_try_this(cls_name):
    t = PAGE_TRY_THIS.get(cls_name)
    return tr(*t) if t else ""


def header_buttons_guide():
    return tr(*HEADER_BUTTONS_GUIDE)


def sidebar_tooltip(spec):
    t = SIDEBAR_TOOLTIPS.get(spec)
    return tr(*t) if t else ""
