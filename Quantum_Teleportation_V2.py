# Quantum_Teleportation V2 



# =====================================================================
# Quantum_Teleportation_V2.py
# =====================================================================
#
# QUANTUM TELEPORTATION V2
#
# Quantum Predictive Core
# Coherent Quantum Resource Memory
# Three-Qubit Teleportation
# Nine-Qubit Qiskit Circuit
# Correlated Bell Phase Resources
# Quantum Historical Evolution
# Exact Born Distribution
# Exact Cardinality Normalization
# Exact Global MAP
#
# NO CLASSICAL ML
# NO EM
# NO ADAM
# NO CLASSICAL REGRESSOR
# NO RIDGE
# NO L-BFGS-B
# NO RANDOM SAMPLING
#
# LOTO 7/39
#
# Python 3.11.13
# Qiskit 1.4.4
# Apple M1 Pro
# 16 GB RAM
#
# Lokalna simulacija kvantnih kola.
# Bez izvrsavanja na fizickom kvantnom racunaru.
#
# =====================================================================


import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")

import math
import random
import hashlib
import itertools
import re

from pathlib import Path
from dataclasses import dataclass

import numpy as np

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit.quantum_info import Operator
from qiskit.quantum_info import partial_trace


# =====================================================================
# REPRODUKTIVNOST
# =====================================================================

random.seed(39)
np.random.seed(39)


# =====================================================================
# CSV FAJLOVI
# =====================================================================



FILES = (
    Path("/Users/4c/Desktop/GHQ/data/loto7_4740_k101.csv"),
    Path("/Users/4c/Desktop/GHQ/data/loto7_4740_k101_loto_2992.csv"),
    Path("/Users/4c/Desktop/GHQ/data/loto7_4740_k101_loto_plus_1748.csv"),
)



# =====================================================================
# KONFIGURACIJA
# =====================================================================

N_NUMBERS = 39
DRAW_SIZE = 7

BLOCK_WIDTH = 3
N_BLOCKS = 13

N_CONTEXTS = 8
N_PATTERNS = 8

MEMORY_QUBITS = 3
TELEPORTATION_QUBITS = 9

MEMORY_DIMENSION = 8
TELEPORTATION_DIMENSION = 512

MAX_CONSECUTIVE = 4

TRAIN_FRACTION = 0.70
VALIDATION_FRACTION = 0.15

MIN_ROWS = 150

EPS = 1.0e-14

DETAILS = False
RUN_INTERNAL_CHECKS = True

LINE = "=" * 66

BLOCK_IDS = np.arange(
    N_BLOCKS,
    dtype=np.int64
)

BLOCKS = tuple(

    tuple(
        range(
            start,
            start + BLOCK_WIDTH
        )
    )

    for start in range(
        0,
        N_NUMBERS,
        BLOCK_WIDTH
    )

)

PATTERNS = np.array(

    [

        [

            (code >> position) & 1

            for position in range(
                BLOCK_WIDTH
            )

        ]

        for code in range(
            N_PATTERNS
        )

    ],

    dtype=np.int64

)

CARDINALITIES = PATTERNS.sum(
    axis=1
)

BIT_WEIGHTS = np.array(

    [1, 2, 4],

    dtype=np.int64

)


# =====================================================================
# PARAMETRI KVANTNE DINAMIKE
# =====================================================================

@dataclass(frozen=True)
class QuantumConfiguration:

    interaction: float

    phase: float

    entanglement: float

    payload_shift: float


CONFIGURATIONS = (

    QuantumConfiguration(
        0.003,
        0.019,
        0.004,
        0.015
    ),

    QuantumConfiguration(
        0.006,
        0.027,
        0.007,
        0.025
    ),

    QuantumConfiguration(
        0.010,
        0.041,
        0.010,
        0.035
    ),

    QuantumConfiguration(
        0.015,
        0.057,
        0.014,
        0.045
    ),

    QuantumConfiguration(
        0.022,
        0.073,
        0.019,
        0.060
    ),

)


# =====================================================================
# POMOCNE FUNKCIJE
# =====================================================================

def require(condition, message):

    if not condition:

        raise RuntimeError(message)


def resolve_files():

    if all(

        path.is_file()

        for path in FILES

    ):

        return FILES

    if all(

        path.is_file()

        for path in ALTERNATIVE_FILES

    ):

        return ALTERNATIVE_FILES

    missing = [

        str(path)

        for path in FILES

        if not path.is_file()

    ]

    raise FileNotFoundError(

        "Nije pronadjena kompletna grupa CSV fajlova: "

        + " | ".join(missing)

    )


def format_combination(combination):

    return " ".join(

        f"{int(number):02d}"

        for number in combination

    )


def make_signature(*arrays):

    digest = hashlib.sha256()

    for array in arrays:

        value = np.ascontiguousarray(
            array
        )

        digest.update(

            str(value.shape).encode("ascii")

        )

        digest.update(

            value.tobytes()

        )

    return digest.hexdigest()


def maximum_run(combination):

    values = sorted(

        int(number)

        for number in combination

    )

    if not values:

        return 0

    longest = 1
    current = 1

    for previous, value in zip(

        values[:-1],

        values[1:]

    ):

        if value == previous + 1:

            current += 1

        else:

            current = 1

        longest = max(

            longest,

            current

        )

    return longest


def validate_combination(combination):

    require(

        len(combination) == DRAW_SIZE,

        "NEXT nema sedam brojeva."

    )

    require(

        len(set(combination)) == DRAW_SIZE,

        "NEXT sadrzi duplikate."

    )

    require(

        all(

            1 <= int(number) <= N_NUMBERS

            for number in combination

        ),

        "NEXT ima broj izvan intervala 1-39."

    )

    require(

        maximum_run(combination) <= MAX_CONSECUTIVE,

        "NEXT ima vise od cetiri uzastopna broja."

    )


# =====================================================================
# UCITAVANJE CSV PODATAKA
# =====================================================================

def load_csv(path):

    rows = []

    with path.open(

        "r",

        encoding="utf-8-sig",

        newline=""

    ) as handle:

        for line_number, raw in enumerate(

            handle,

            1

        ):

            line = raw.strip()

            if not line:

                continue

            line = line.replace('"', "")

            parts = [

                item

                for item in re.split(

                    r"[,;\s|]+",

                    line

                )

                if item

            ]

            if len(parts) != DRAW_SIZE:

                raise ValueError(

                    f"{path.name}, red {line_number}: "

                    f"ocekujem sedam brojeva, dobijeno {len(parts)}."

                )

            try:

                values = tuple(

                    int(item)

                    for item in parts

                )

            except ValueError as error:

                raise ValueError(

                    f"{path.name}, red {line_number}: "

                    "neispravan ceo broj."

                ) from error

            if len(set(values)) != DRAW_SIZE:

                raise ValueError(

                    f"{path.name}, red {line_number}: "

                    "duplirani brojevi."

                )

            if min(values) < 1 or max(values) > N_NUMBERS:

                raise ValueError(

                    f"{path.name}, red {line_number}: "

                    "broj izvan intervala 1-39."

                )

            rows.append(

                tuple(sorted(values))

            )

    require(

        len(rows) >= MIN_ROWS,

        f"{path.name}: nedovoljno istorijskih kola."

    )

    return np.asarray(

        rows,

        dtype=np.int16

    )


def encode_draws(draws):

    encoded = np.zeros(

        (len(draws), N_NUMBERS),

        dtype=np.uint8

    )

    encoded[

        np.arange(len(draws))[:, None],

        draws - 1

    ] = 1

    require(

        np.all(

            encoded.sum(axis=1) == DRAW_SIZE

        ),

        "Pogresno binarno kodiranje."

    )

    return encoded


# =====================================================================
# KODIRANJE TROJKI
# =====================================================================
#
# Svaka trojka ima osam mogucih obrazaca.
#
# Qiskit little-endian:
#
#     code = b0 + 2*b1 + 4*b2
#
# 0 = 000
# 1 = 100
# 2 = 010
# 3 = 110
# 4 = 001
# 5 = 101
# 6 = 011
# 7 = 111
#
# Prikaz iznad prati redosled brojeva u trojci.
#
# Svaki obrazac je dozvoljen.
# Broj izabranih clanova grupe nije unapred odredjen.
#
# =====================================================================

def encode_block_patterns(encoded):

    n = len(encoded)

    grouped = encoded.reshape(

        n,

        N_BLOCKS,

        BLOCK_WIDTH

    ).astype(np.int64)

    codes = np.sum(

        grouped * BIT_WEIGHTS,

        axis=2

    )

    require(

        np.all(codes >= 0) and

        np.all(codes < N_PATTERNS),

        "Pogresan kod trojke."

    )

    reconstructed = PATTERNS[

        codes

    ].reshape(

        n,

        N_NUMBERS

    )

    require(

        np.array_equal(

            reconstructed,

            encoded

        ),

        "Kodiranje trojki nije reverzibilno."

    )

    require(

        np.all(

            CARDINALITIES[codes].sum(axis=1)

            == DRAW_SIZE

        ),

        "Kodirana kombinacija nema sedam brojeva."

    )

    return codes


# =====================================================================
# KVANTNA MEMORIJA BELL RESURSA
# =====================================================================
#
# Svaka grupa ima osam istorijskih konteksta.
#
# Svaki kontekst ima trokubitsko stanje:
#
#     |R> = suma_z a_z |z>
#
# Ove amplitude odredjuju koherentnu pripremu
# tri Bellova para.
#
# Memorija se menja iskljucivo unitarnim Qiskit kolima.
#
# Nema brojaca istorijske frekvencije.
# Nema EM algoritma.
# Nema klasicnog procenjivanja tezina kanala.
#
# =====================================================================

class QuantumResourceEvolution:

    def __init__(

        self,

        configuration

    ):

        self.configuration = configuration

        self.operators = np.empty(

            (

                N_CONTEXTS,

                N_PATTERNS,

                MEMORY_DIMENSION,

                MEMORY_DIMENSION

            ),

            dtype=np.complex128

        )

        for context in range(N_CONTEXTS):

            for observed in range(N_PATTERNS):

                circuit = self.build_circuit(

                    context,

                    observed

                )

                operator = np.asarray(

                    Operator(circuit).data,

                    dtype=np.complex128

                )

                self.operators[

                    context,

                    observed

                ] = operator

        identity = np.eye(

            MEMORY_DIMENSION,

            dtype=np.complex128

        )

        products = (

            self.operators.conj().swapaxes(

                -1,

                -2

            )

            @ self.operators

        )

        require(

            np.allclose(

                products,

                identity,

                atol=1.0e-10,

                rtol=0.0

            ),

            "Operator kvantne memorije nije unitaran."

        )

    def build_circuit(

        self,

        context,

        observed

    ):

        previous = PATTERNS[context]

        current = PATTERNS[observed]

        configuration = self.configuration

        interaction = configuration.interaction

        phase = configuration.phase

        entanglement = configuration.entanglement

        circuit = QuantumCircuit(

            MEMORY_QUBITS

        )

        # ---------------------------------------------------------
        # 1. KODIRANJE PRETHODNOG STANJA
        # ---------------------------------------------------------

        for qubit in range(MEMORY_QUBITS):

            previous_bit = int(

                previous[qubit]

            )

            sign = (

                1.0 if previous_bit

                else -1.0

            )

            circuit.rz(

                sign * phase,

                qubit

            )

        # ---------------------------------------------------------
        # 2. KVANTNI UPIS STVARNOG REZULTATA
        # ---------------------------------------------------------
        #
        # Strukturni odnos 7/39 koristi se za centriranje
        # binarnog impulsa.
        #
        # Ne racunamo istorijske ucestalosti.

        for qubit in range(MEMORY_QUBITS):

            bit = int(

                current[qubit]

            )

            impulse = (

                bit -

                DRAW_SIZE / N_NUMBERS

            )

            circuit.ry(

                2.0 * interaction * impulse,

                qubit

            )

        # ---------------------------------------------------------
        # 3. KOHERENTNA INTERAKCIJA CLANOVA TROJKE
        # ---------------------------------------------------------

        for first, second in (

            (0, 1),

            (1, 2),

            (0, 2)

        ):

            a = int(current[first])

            b = int(current[second])

            previous_a = int(previous[first])

            previous_b = int(previous[second])

            parity_change = (

                (a ^ b) ^

                (previous_a ^ previous_b)

            )

            sign = (

                1.0 if parity_change

                else -1.0

            )

            centered_pair = (

                (a - DRAW_SIZE / N_NUMBERS)

                *

                (b - DRAW_SIZE / N_NUMBERS)

            )

            circuit.rxx(

                entanglement * centered_pair,

                first,

                second

            )

            circuit.rzz(

                sign * phase * 0.37,

                first,

                second

            )

        # ---------------------------------------------------------
        # 4. VREMENSKA FAZA
        # ---------------------------------------------------------

        for qubit in range(MEMORY_QUBITS):

            delta = (

                int(current[qubit]) -

                int(previous[qubit])

            )

            circuit.rz(

                phase * delta,

                qubit

            )

        return circuit

    def evolve(

        self,

        amplitudes,

        contexts,

        observed

    ):

        operators = self.operators[

            contexts,

            observed

        ]

        result = np.einsum(

            "bij,bj->bi",

            operators,

            amplitudes

        )

        norms = np.sum(

            np.abs(result) ** 2,

            axis=1

        )

        require(

            np.all(np.isfinite(norms)),

            "Kvantna memorija ima nekonacnu normu."

        )

        require(

            np.max(

                np.abs(norms - 1.0)

            ) < 1.0e-9,

            "Kvantna evolucija ne cuva normu."

        )

        # Numericka stabilizacija posle velikog broja
        # uzastopnih unitarnih transformacija.

        result /= np.sqrt(

            norms

        )[:, None]

        return result


# =====================================================================
# QUANTUM TELEPORTATION
# =====================================================================
#
# Devet kubita:
#
# q0 q1 q2:
#     ulazno kvantno stanje
#
# q3 q4 q5:
#     Alice - prve polovine Bellovih parova
#
# q6 q7 q8:
#     Bob - druge polovine Bellovih parova
#
# Memorijsko stanje:
#
#     suma_z a_z |z>
#
# Preslikavanje resursa:
#
#     |z> -> (I tensor Z^z) |Phi+>^3
#
# Rezultat je koherentna superpozicija
# osam konfiguracija Bellovih faza.
#
# =====================================================================

class QuantumTeleportation:

    def __init__(

        self,

        configuration

    ):

        self.configuration = configuration

        self.base_angle = math.acos(

            1.0 -

            2.0 * DRAW_SIZE / N_NUMBERS

        )

        self.effects = np.empty(

            (

                N_CONTEXTS,

                N_PATTERNS,

                MEMORY_DIMENSION,

                MEMORY_DIMENSION

            ),

            dtype=np.complex128

        )

        self.transfer_amplitudes = np.empty(

            (

                N_CONTEXTS,

                TELEPORTATION_DIMENSION,

                MEMORY_DIMENSION

            ),

            dtype=np.complex128

        )

        self.compile_transfer()

    def prepare_payload(

        self,

        circuit,

        context

    ):

        pattern = PATTERNS[context]

        shift = self.configuration.payload_shift

        # Koherentno fazno kodiranje ulaznog konteksta.

        for qubit in range(BLOCK_WIDTH):

            bit = int(

                pattern[qubit]

            )

            direction = (

                bit -

                DRAW_SIZE / N_NUMBERS

            )

            theta = (

                self.base_angle +

                shift * direction

            )

            circuit.h(

                qubit

            )

            circuit.rz(

                theta,

                qubit

            )

        # Uvodimo korelaciju faza ulazne trojke.

        for first, second in (

            (0, 1),

            (1, 2),

            (0, 2)

        ):

            parity = (

                int(pattern[first]) ^

                int(pattern[second])

            )

            orientation = (

                1.0 if parity

                else -1.0

            )

            circuit.rzz(

                0.50 * shift * orientation,

                first,

                second

            )

    def prepare_resource(

        self,

        circuit,

        resource_basis=None,

        resource_state=None

    ):

        require(

            not (

                resource_basis is not None

                and

                resource_state is not None

            ),

            "Bellov resurs ima dve istovremene pripreme."

        )

        if resource_state is not None:

            resource_state = np.asarray(

                resource_state,

                dtype=np.complex128

            )

            require(

                resource_state.shape == (8,),

                "Bellov resurs zahteva osam amplituda."

            )

            norm = float(

                np.vdot(

                    resource_state,

                    resource_state

                ).real

            )

            require(

                abs(norm - 1.0) < 1.0e-9,

                "Resurs teleportacije nije normalizovan."

            )

            circuit.initialize(

                resource_state / math.sqrt(norm),

                [6, 7, 8]

            )

        elif resource_basis is not None:

            for position in range(BLOCK_WIDTH):

                if resource_basis & (1 << position):

                    circuit.x(

                        6 + position

                    )

        # H na Bobovim kubitima i CX prema Alice
        # pripremaju fazno kodirane Bellove parove.

        for position in range(BLOCK_WIDTH):

            alice = 3 + position

            bob = 6 + position

            circuit.h(

                bob

            )

            circuit.cx(

                bob,

                alice

            )

    def teleport(

        self,

        circuit

    ):

        # Bellova transformacija.

        for position in range(BLOCK_WIDTH):

            source = position

            alice = 3 + position

            circuit.cx(

                source,

                alice

            )

            circuit.h(

                source

            )

        # Koherentne teleportacione korekcije.
        #
        # Odlozeno merenje omogucava egzaktnu simulaciju
        # bez slucajnog uzorkovanja.

        for position in range(BLOCK_WIDTH):

            source = position

            alice = 3 + position

            bob = 6 + position

            circuit.cx(

                alice,

                bob

            )

            circuit.cz(

                source,

                bob

            )

    def measurement_basis(

        self,

        circuit

    ):

        for bob in (6, 7, 8):

            circuit.h(

                bob

            )

    def build_circuit(

        self,

        context,

        resource_basis=None,

        resource_state=None,

        include_readout=True

    ):

        circuit = QuantumCircuit(

            TELEPORTATION_QUBITS

        )

        self.prepare_payload(

            circuit,

            context

        )

        self.prepare_resource(

            circuit,

            resource_basis=resource_basis,

            resource_state=resource_state

        )

        self.teleport(

            circuit

        )

        if include_readout:

            self.measurement_basis(

                circuit

            )

        return circuit

    def direct_amplitudes(

        self,

        context,

        resource_state

    ):

        circuit = self.build_circuit(

            context,

            resource_state=resource_state

        )

        state = Statevector.from_instruction(

            circuit

        )

        return np.asarray(

            state.data,

            dtype=np.complex128

        )

    def compile_transfer(self):

        # ---------------------------------------------------------
        # Egzaktno Qiskit preslikavanje baznih resursa.
        #
        # Za svaki od osam istorijskih konteksta racunamo
        # svih osam baznih teleportacionih stanja.
        #
        # Linearna kvantna evolucija omogucava primenu
        # ovih amplituda na proizvoljnu memoriju.
        #
        # Nema aproksimacije brojem merenja.
        # ---------------------------------------------------------

        for context in range(N_CONTEXTS):

            transfer = np.empty(

                (

                    TELEPORTATION_DIMENSION,

                    MEMORY_DIMENSION

                ),

                dtype=np.complex128

            )

            for basis in range(MEMORY_DIMENSION):

                circuit = self.build_circuit(

                    context,

                    resource_basis=basis

                )

                state = Statevector.from_instruction(

                    circuit

                )

                transfer[:, basis] = np.asarray(

                    state.data,

                    dtype=np.complex128

                )

            identity = (

                transfer.conj().T @

                transfer

            )

            require(

                np.allclose(

                    identity,

                    np.eye(MEMORY_DIMENSION),

                    atol=1.0e-10,

                    rtol=0.0

                ),

                "Teleportaciono preslikavanje nije izometrija."

            )

            self.transfer_amplitudes[

                context

            ] = transfer

            # Bobovi kubiti q6, q7 i q8
            # predstavljaju tri najvisa bita.
            #
            # Svaki Bobov obrazac sadrzi 64 grane
            # preostalih sest kubita.

            for output in range(N_PATTERNS):

                start = 64 * output

                stop = start + 64

                selected = transfer[

                    start:stop,

                    :

                ]

                effect = (

                    selected.conj().T @

                    selected

                )

                self.effects[

                    context,

                    output

                ] = effect

            combined = self.effects[

                context

            ].sum(axis=0)

            require(

                np.allclose(

                    combined,

                    np.eye(MEMORY_DIMENSION),

                    atol=1.0e-10,

                    rtol=0.0

                ),

                "Teleportacioni POVM nije kompletan."

            )

    def predict(

        self,

        memory,

        contexts

    ):

        memory = np.asarray(

            memory,

            dtype=np.complex128

        )

        contexts = np.asarray(

            contexts,

            dtype=np.int64

        )

        selected_effects = self.effects[

            contexts

        ]

        # Bornovo pravilo:
        #
        # P(y) = <R| E_y |R>
        #
        # E_y je egzaktno izveden iz devetokubitnog
        # Qiskit teleportacionog kola.

        probabilities = np.einsum(

            "bi,boij,bj->bo",

            memory.conj(),

            selected_effects,

            memory

        )

        require(

            np.max(

                np.abs(probabilities.imag)

            ) < 1.0e-9,

            "Teleportaciona verovatnoca ima imaginarnu komponentu."

        )

        probabilities = probabilities.real

        require(

            np.all(np.isfinite(probabilities)),

            "Teleportacija daje nekonacne vrednosti."

        )

        require(

            np.all(probabilities >= -1.0e-10),

            "Negativna Bornova verovatnoca."

        )

        require(

            np.allclose(

                probabilities.sum(axis=1),

                1.0,

                atol=1.0e-9,

                rtol=0.0

            ),

            "Izlaz teleportacije nije normalizovan."

        )

        probabilities = np.maximum(

            probabilities,

            EPS

        )

        probabilities /= probabilities.sum(

            axis=1,

            keepdims=True

        )

        return probabilities

    def ideal_prediction(

        self,

        contexts

    ):

        ideal = np.zeros(

            (len(contexts), MEMORY_DIMENSION),

            dtype=np.complex128

        )

        ideal[:, 0] = 1.0

        return self.predict(

            ideal,

            contexts

        )


# =====================================================================
# KVANTNA PREDIKTIVNA MEMORIJA
# =====================================================================
#
# Ukupan broj odvojenih memorija:
#
#     13 grupa * 8 konteksta = 104
#
# Memorija se na simulatoru cuva u amplitudnom obliku.
#
# Ocitavanje koristi matematicku simulaciju kanala.
#
# Na fizickom kvantnom racunaru bila bi potrebna ponovna
# priprema resursa nakon svakog potrosenog Bellovog para.
#
# =====================================================================

class QuantumMemoryModel:

    def __init__(

        self,

        configuration,

        evolution=None,

        teleportation=None

    ):

        self.configuration = configuration

        if evolution is None:

            evolution = QuantumResourceEvolution(

                configuration

            )

        if teleportation is None:

            teleportation = QuantumTeleportation(

                configuration

            )

        self.evolution = evolution

        self.teleportation = teleportation

        self.memory = np.zeros(

            (

                N_BLOCKS,

                N_CONTEXTS,

                MEMORY_DIMENSION

            ),

            dtype=np.complex128

        )

        # Pocetni idealni Bellov resurs.

        self.memory[:, :, 0] = 1.0

        self.transitions = 0

    def selected_memory(

        self,

        contexts

    ):

        contexts = np.asarray(

            contexts,

            dtype=np.int64

        )

        require(

            contexts.shape == (N_BLOCKS,),

            "Pogresan broj konteksta."

        )

        return self.memory[

            BLOCK_IDS,

            contexts

        ]

    def predict(

        self,

        contexts

    ):

        selected = self.selected_memory(

            contexts

        )

        return self.teleportation.predict(

            selected,

            contexts

        )

    def predict_ideal(

        self,

        contexts

    ):

        return self.teleportation.ideal_prediction(

            contexts

        )

    def update(

        self,

        previous,

        observed

    ):

        previous = np.asarray(

            previous,

            dtype=np.int64

        )

        observed = np.asarray(

            observed,

            dtype=np.int64

        )

        current_memory = self.memory[

            BLOCK_IDS,

            previous

        ]

        updated = self.evolution.evolve(

            current_memory,

            previous,

            observed

        )

        self.memory[

            BLOCK_IDS,

            previous

        ] = updated

        self.transitions += 1

    def validate_memory(self):

        norms = np.sum(

            np.abs(self.memory) ** 2,

            axis=-1

        )

        require(

            np.allclose(

                norms,

                1.0,

                atol=1.0e-9,

                rtol=0.0

            ),

            "Kvantna memorija nije normalizovana."

        )

        require(

            np.all(np.isfinite(self.memory)),

            "Memorija sadrzi neispravne amplitude."

        )


# =====================================================================
# HRONOLOSKA KVANTNA EVOLUCIJA
# =====================================================================

@dataclass
class QuantumSequence:

    probabilities: np.ndarray

    ideal_probabilities: np.ndarray

    model: QuantumMemoryModel


def run_sequence(

    codes,

    configuration,

    start_scoring,

    stop_transition,

    include_reference=False

):

    require(

        0 <= start_scoring < stop_transition <= len(codes) - 1,

        "Neispravan istorijski interval."

    )

    model = QuantumMemoryModel(

        configuration

    )

    size = (

        stop_transition -

        start_scoring

    )

    probabilities = np.empty(

        (

            size,

            N_BLOCKS,

            N_PATTERNS

        ),

        dtype=np.float64

    )

    if include_reference:

        ideal_probabilities = np.empty_like(

            probabilities

        )

    else:

        ideal_probabilities = None

    for position in range(

        stop_transition

    ):

        previous = codes[

            position

        ]

        if position >= start_scoring:

            destination = (

                position -

                start_scoring

            )

            # -----------------------------------------------------
            # Predikcija pre posmatranja stvarnog rezultata.
            # -----------------------------------------------------

            probabilities[

                destination

            ] = model.predict(

                previous

            )

            if include_reference:

                ideal_probabilities[

                    destination

                ] = model.predict_ideal(

                    previous

                )

        # ---------------------------------------------------------
        # Stvarni naredni rezultat tek sada ulazi u memoriju.
        # ---------------------------------------------------------

        observed = codes[

            position + 1

        ]

        model.update(

            previous,

            observed

        )

    require(

        model.transitions == stop_transition,

        "Nisu obradjeni svi istorijski prelazi."

    )

    model.validate_memory()

    return QuantumSequence(

        probabilities=probabilities,

        ideal_probabilities=ideal_probabilities,

        model=model

    )


# =====================================================================
# EXACT CARDINALITY NORMALIZATION
# =====================================================================
#
# Svaka grupa daje zajednicku kvantnu raspodelu
# osam mogucih izlaznih obrazaca.
#
# Za grupu g:
#
#     G_g(z) = suma_y P_g(y) z^|y|
#
# Za svih trinaest grupa:
#
#     G(z) = proizvod G_g(z)
#
# Z_7 = koeficijent uz z^7.
#
# Ovim uslovljavamo zajednicku raspodelu
# na tacno sedam izabranih brojeva.
#
# =====================================================================

def exact_cardinality_mass(

    probabilities,

    cardinality

):

    probabilities = np.asarray(

        probabilities,

        dtype=np.float64

    )

    if probabilities.ndim == 2:

        probabilities = probabilities[

            None,

            :,

            :

        ]

    batch, groups, pattern_count = (

        probabilities.shape

    )

    require(

        pattern_count == N_PATTERNS,

        "Pogresan broj teleportacionih obrazaca."

    )

    require(

        0 <= cardinality <= groups * BLOCK_WIDTH,

        "Pogresan kardinalitet."

    )

    dp = np.zeros(

        (batch, cardinality + 1),

        dtype=np.float64

    )

    dp[:, 0] = 1.0

    for group in range(groups):

        local = probabilities[

            :,

            group,

            :

        ]

        polynomial = np.zeros(

            (batch, BLOCK_WIDTH + 1),

            dtype=np.float64

        )

        for count in range(

            BLOCK_WIDTH + 1

        ):

            mask = (

                CARDINALITIES == count

            )

            polynomial[:, count] = (

                local[:, mask].sum(

                    axis=1

                )

            )

        require(

            np.allclose(

                polynomial.sum(axis=1),

                1.0,

                atol=1.0e-9,

                rtol=0.0

            ),

            "Lokalna raspodela nije normalizovana."

        )

        next_dp = np.zeros_like(

            dp

        )

        for count in range(

            min(

                BLOCK_WIDTH,

                cardinality

            ) + 1

        ):

            next_dp[:, count:] += (

                dp[

                    :,

                    :cardinality + 1 - count

                ]

                *

                polynomial[

                    :,

                    count,

                    None

                ]

            )

        dp = next_dp

    mass = dp[

        :,

        cardinality

    ]

    require(

        np.all(np.isfinite(mass)),

        "Nekonacan normalizacioni faktor."

    )

    require(

        np.all(mass >= 0.0) and

        np.all(mass <= 1.0 + 1.0e-9),

        "Normalizacioni faktor izvan granica."

    )

    return mass


# =====================================================================
# NEGATIVE LOG LIKELIHOOD
# =====================================================================

def conditional_nll(

    probabilities,

    targets,

    cardinality=DRAW_SIZE

):

    probabilities = np.asarray(

        probabilities,

        dtype=np.float64

    )

    targets = np.asarray(

        targets,

        dtype=np.int64

    )

    batch, groups, _ = probabilities.shape

    require(

        targets.shape == (batch, groups),

        "Ciljevi i predikcije nisu poravnati."

    )

    require(

        np.all(

            CARDINALITIES[targets].sum(axis=1)

            == cardinality

        ),

        "Ciljna kombinacija ima pogresan kardinalitet."

    )

    selected = np.take_along_axis(

        probabilities,

        targets[:, :, None],

        axis=2

    )[:, :, 0]

    require(

        np.all(selected > 0.0),

        "Posmatrani obrazac ima nultu masu."

    )

    log_joint = np.log(

        selected

    ).sum(axis=1)

    normalizer = exact_cardinality_mass(

        probabilities,

        cardinality

    )

    require(

        np.all(normalizer > 0.0),

        "Nulta masa trazenog kardinaliteta."

    )

    log_probability = (

        log_joint -

        np.log(normalizer)

    )

    require(

        np.all(log_probability <= 1.0e-8),

        "Uslovna verovatnoca veca je od jedan."

    )

    nll = -float(

        np.mean(log_probability)

    )

    require(

        math.isfinite(nll),

        "NLL nije konacan."

    )

    return nll


# =====================================================================
# HRONOLOSKA VALIDACIJA
# =====================================================================

def select_configuration(

    codes,

    train_end,

    validation_end

):

    validation_targets = codes[

        train_end + 1:

        validation_end + 1

    ]

    best_configuration = None

    best_nll = math.inf

    scores = []

    for configuration in CONFIGURATIONS:

        sequence = run_sequence(

            codes,

            configuration,

            start_scoring=train_end,

            stop_transition=validation_end,

            include_reference=False

        )

        nll = conditional_nll(

            sequence.probabilities,

            validation_targets

        )

        scores.append(

            (

                configuration,

                nll

            )

        )

        if nll < best_nll:

            best_nll = nll

            best_configuration = configuration

    require(

        best_configuration is not None,

        "Validacija nije izabrala konfiguraciju."

    )

    return (

        best_configuration,

        best_nll,

        scores

    )


# =====================================================================
# PRELAZI IZMEDJU TELEPORTOVANIH OBRAZACA
# =====================================================================
#
# Svaka trojka moze da sadrzi:
#
#     0, 1, 2 ili 3 broja.
#
# Pamtimo broj uzastopnih jedinica na kraju prethodne
# grupe i proveravamo nastavak kroz novu trojku.
#
# =====================================================================

def build_run_transitions(

    maximum_allowed

):

    transitions = np.full(

        (

            maximum_allowed + 1,

            N_PATTERNS

        ),

        -1,

        dtype=np.int64

    )

    for incoming in range(

        maximum_allowed + 1

    ):

        for code in range(

            N_PATTERNS

        ):

            run = incoming

            allowed = True

            for bit in PATTERNS[code]:

                if bit == 1:

                    run += 1

                    if run > maximum_allowed:

                        allowed = False

                        break

                else:

                    run = 0

            if allowed:

                transitions[

                    incoming,

                    code

                ] = run

    return transitions


# =====================================================================
# EXACT GLOBAL MAP
# =====================================================================
#
# Dinamicko programiranje preko teleportovanih obrazaca.
#
# Stanje:
#
#     broj obradjenih trojki
#     broj izabranih brojeva
#     duzina zavrsnog uzastopnog niza
#
# Svaki prelaz dodaje ceo kvantni obrazac.
#
# Nema pojedinacnog rangiranja brojeva.
# Nema nasumicnog generisanja kombinacija.
# Nema naknadnog dopunjavanja.
#
# =====================================================================

@dataclass
class MAPSolution:

    combination: tuple

    pattern_codes: tuple

    log_joint: float


def exact_global_map(

    probabilities,

    cardinality,

    maximum_allowed

):

    probabilities = np.asarray(

        probabilities,

        dtype=np.float64

    )

    groups, pattern_count = probabilities.shape

    require(

        pattern_count == N_PATTERNS,

        "MAP ima pogresan broj obrazaca."

    )

    require(

        np.all(probabilities >= 0.0),

        "Negativna MAP verovatnoca."

    )

    transitions = build_run_transitions(

        maximum_allowed

    )

    states = {

        (0, 0): (

            0.0,

            tuple(),

            tuple()

        )

    }

    for group in range(groups):

        next_states = {}

        remaining_numbers = (

            groups -

            group -

            1

        ) * BLOCK_WIDTH

        for (

            count,

            incoming_run

        ), (

            old_score,

            old_combination,

            old_codes

        ) in states.items():

            for code in range(

                N_PATTERNS

            ):

                probability = float(

                    probabilities[

                        group,

                        code

                    ]

                )

                if probability <= 0.0:

                    continue

                added = int(

                    CARDINALITIES[code]

                )

                new_count = (

                    count +

                    added

                )

                if new_count > cardinality:

                    continue

                if (

                    new_count +

                    remaining_numbers

                    < cardinality

                ):

                    continue

                outgoing_run = int(

                    transitions[

                        incoming_run,

                        code

                    ]

                )

                if outgoing_run < 0:

                    continue

                selected = tuple(

                    group * BLOCK_WIDTH +

                    position +

                    1

                    for position, bit in enumerate(

                        PATTERNS[code]

                    )

                    if bit == 1

                )

                combination = (

                    old_combination +

                    selected

                )

                codes = (

                    old_codes +

                    (code,)

                )

                score = (

                    old_score +

                    math.log(probability)

                )

                key = (

                    new_count,

                    outgoing_run

                )

                previous = next_states.get(

                    key

                )

                if (

                    previous is None

                    or

                    score > previous[0]

                    or

                    (

                        score == previous[0]

                        and

                        combination < previous[1]

                    )

                ):

                    next_states[key] = (

                        score,

                        combination,

                        codes

                    )

        states = next_states

        require(

            len(states) > 0,

            "MAP nema dozvoljenih prelaza."

        )

    candidates = [

        value

        for (count, run), value in states.items()

        if count == cardinality

    ]

    require(

        len(candidates) > 0,

        "Nema dozvoljenog globalnog maksimuma."

    )

    best = min(

        candidates,

        key=lambda item: (

            -item[0],

            item[1]

        )

    )

    return MAPSolution(

        combination=best[1],

        pattern_codes=best[2],

        log_joint=float(best[0])

    )


# =====================================================================
# EGZAKTNE USLOVNE MARGINE
# =====================================================================

def conditional_marginals(

    probabilities,

    cardinality

):

    groups = len(probabilities)

    denominator = float(

        exact_cardinality_mass(

            probabilities,

            cardinality

        )[0]

    )

    require(

        denominator > 0.0,

        "Nulta masa za uslovne margine."

    )

    result = np.zeros(

        groups * BLOCK_WIDTH,

        dtype=np.float64

    )

    for group in range(groups):

        other = np.concatenate(

            (

                probabilities[:group],

                probabilities[group + 1:]

            ),

            axis=0

        )

        remaining_mass = {}

        for count in range(

            BLOCK_WIDTH + 1

        ):

            required = (

                cardinality -

                count

            )

            if (

                required < 0

                or

                required >

                len(other) * BLOCK_WIDTH

            ):

                remaining_mass[count] = 0.0

            else:

                remaining_mass[count] = float(

                    exact_cardinality_mass(

                        other,

                        required

                    )[0]

                )

        for code in range(

            N_PATTERNS

        ):

            count = int(

                CARDINALITIES[code]

            )

            mass = (

                probabilities[group, code] *

                remaining_mass[count] /

                denominator

            )

            for position, bit in enumerate(

                PATTERNS[code]

            ):

                if bit == 1:

                    index = (

                        group * BLOCK_WIDTH +

                        position

                    )

                    result[index] += mass

    require(

        abs(

            float(result.sum()) -

            cardinality

        ) < 1.0e-7,

        "Zbir uslovnih margina nije ispravan."

    )

    require(

        np.all(result >= -1.0e-10)

        and

        np.all(result <= 1.0 + 1.0e-9),

        "Uslovna margina izvan granica."

    )

    return result


# =====================================================================
# NEXT
# =====================================================================

@dataclass
class NextPrediction:

    combination: tuple

    pattern_codes: tuple

    probabilities: np.ndarray

    marginals: np.ndarray

    normalizer: float

    log_probability: float

    probability: float


def predict_next(

    model,

    last_context

):

    probabilities = model.predict(

        last_context

    )

    require(

        probabilities.shape == (

            N_BLOCKS,

            N_PATTERNS

        ),

        "NEXT ima neispravnu dimenziju."

    )

    normalizer = float(

        exact_cardinality_mass(

            probabilities,

            DRAW_SIZE

        )[0]

    )

    require(

        normalizer > 0.0,

        "NEXT nema masu za sedam brojeva."

    )

    solution = exact_global_map(

        probabilities,

        DRAW_SIZE,

        MAX_CONSECUTIVE

    )

    validate_combination(

        solution.combination

    )

    reconstructed = []

    direct = 0.0

    for group, code in enumerate(

        solution.pattern_codes

    ):

        direct += math.log(

            float(

                probabilities[

                    group,

                    code

                ]

            )

        )

        for position, bit in enumerate(

            PATTERNS[code]

        ):

            if bit == 1:

                reconstructed.append(

                    group * BLOCK_WIDTH +

                    position +

                    1

                )

    require(

        tuple(reconstructed) ==

        solution.combination,

        "Pogresna rekonstrukcija NEXT obrazaca."

    )

    require(

        abs(

            direct -

            solution.log_joint

        ) < 1.0e-10,

        "MAP i direktna verovatnoca se ne slazu."

    )

    log_probability = (

        direct -

        math.log(normalizer)

    )

    require(

        log_probability <= 1.0e-9,

        "NEXT verovatnoca veca je od jedan."

    )

    probability = math.exp(

        log_probability

    )

    marginals = conditional_marginals(

        probabilities,

        DRAW_SIZE

    )

    return NextPrediction(

        combination=solution.combination,

        pattern_codes=solution.pattern_codes,

        probabilities=probabilities.copy(),

        marginals=marginals,

        normalizer=normalizer,

        log_probability=log_probability,

        probability=probability

    )


# =====================================================================
# PROVERA IDEALNE TELEPORTACIJE TRI KUBITA
# =====================================================================

def check_ideal_teleportation(

    teleportation

):

    for context in range(N_CONTEXTS):

        source = QuantumCircuit(

            BLOCK_WIDTH

        )

        teleportation.prepare_payload(

            source,

            context

        )

        original = np.asarray(

            Statevector.from_instruction(

                source

            ).data,

            dtype=np.complex128

        )

        expected = np.outer(

            original,

            original.conj()

        )

        circuit = teleportation.build_circuit(

            context,

            resource_basis=0,

            include_readout=False

        )

        state = Statevector.from_instruction(

            circuit

        )

        reduced = partial_trace(

            state,

            [0, 1, 2, 3, 4, 5]

        )

        require(

            np.allclose(

                reduced.data,

                expected,

                atol=1.0e-10,

                rtol=0.0

            ),

            "Idealna teleportacija nije sacuvala tri kubita."

        )


# =====================================================================
# PROVERA DIREKTNOG DEVETOKUBITNOG KOLA
# =====================================================================

def check_direct_transfer(

    teleportation

):

    memory = np.array(

        [

            0.83 + 0.11j,

            0.12 - 0.19j,

            0.07 + 0.15j,

            -0.16 + 0.05j,

            0.14 - 0.04j,

            0.09 + 0.13j,

            -0.08 - 0.06j,

            0.11 + 0.07j

        ],

        dtype=np.complex128

    )

    memory /= np.linalg.norm(

        memory

    )

    for context in (

        0,

        1,

        3,

        5,

        7

    ):

        direct = teleportation.direct_amplitudes(

            context,

            memory

        )

        compiled = (

            teleportation.transfer_amplitudes[

                context

            ]

            @ memory

        )

        # Globalna faza ne menja fizicko stanje.

        overlap = np.vdot(

            direct,

            compiled

        )

        require(

            abs(

                abs(overlap) - 1.0

            ) < 1.0e-9,

            "Kompajlirano preslikavanje ne odgovara Qiskit stanju."

        )

        direct_probabilities = np.sum(

            np.abs(

                direct.reshape(

                    N_PATTERNS,

                    64

                )

            ) ** 2,

            axis=1

        )

        predicted = teleportation.predict(

            memory[None, :],

            np.array(

                [context],

                dtype=np.int64

            )

        )[0]

        require(

            np.allclose(

                direct_probabilities,

                predicted,

                atol=1.0e-10,

                rtol=0.0

            ),

            "Predikcija se ne slaze sa direktnom teleportacijom."

        )


# =====================================================================
# PROVERA FAZNIH BELL RESURSA
# =====================================================================

def check_bell_phase_resources(

    teleportation

):

    for context in (

        0,

        3,

        7

    ):

        ideal = teleportation.ideal_prediction(

            np.array(

                [context],

                dtype=np.int64

            )

        )[0]

        for basis in range(

            MEMORY_DIMENSION

        ):

            resource = np.zeros(

                MEMORY_DIMENSION,

                dtype=np.complex128

            )

            resource[basis] = 1.0

            actual = teleportation.predict(

                resource[None, :],

                np.array(

                    [context],

                    dtype=np.int64

                )

            )[0]

            expected = ideal[

                np.arange(N_PATTERNS) ^ basis

            ]

            require(

                np.allclose(

                    actual,

                    expected,

                    atol=1.0e-10,

                    rtol=0.0

                ),

                "Fazni Bellov resurs ne daje ocekivani izlaz."

            )


# =====================================================================
# PROVERA ISTORIJSKE INTERFERENCIJE
# =====================================================================

def check_resource_evolution(

    evolution

):

    initial = np.zeros(

        MEMORY_DIMENSION,

        dtype=np.complex128

    )

    initial[0] = 1.0

    first = (

        evolution.operators[0, 1] @

        initial

    )

    second = (

        evolution.operators[0, 3] @

        first

    )

    reversed_first = (

        evolution.operators[0, 3] @

        initial

    )

    reversed_second = (

        evolution.operators[0, 1] @

        reversed_first

    )

    overlap = abs(

        np.vdot(

            second,

            reversed_second

        )

    )

    difference = np.max(

        np.abs(

            np.abs(second) ** 2 -

            np.abs(reversed_second) ** 2

        )

    )

    require(

        overlap <= 1.0 + 1.0e-10,

        "Neispravan preklop stanja."

    )

    # Komutator proverava da redosled operacija
    # moze menjati istorijsku evoluciju.

    first_operator = evolution.operators[

        0,

        1

    ]

    second_operator = evolution.operators[

        0,

        3

    ]

    commutator = (

        first_operator @ second_operator -

        second_operator @ first_operator

    )

    require(

        np.linalg.norm(commutator) > 1.0e-12,

        "Istorijske operacije neocekivano komutiraju."

    )

    require(

        np.isfinite(difference),

        "Neispravna interferencija memorije."

    )


# =====================================================================
# PROVERA UTICAJA ISTORIJE NA PREDIKCIJU
# =====================================================================

def check_memory_response(

    configuration,

    evolution,

    teleportation

):

    first = QuantumMemoryModel(

        configuration,

        evolution=evolution,

        teleportation=teleportation

    )

    second = QuantumMemoryModel(

        configuration,

        evolution=evolution,

        teleportation=teleportation

    )

    previous = np.zeros(

        N_BLOCKS,

        dtype=np.int64

    )

    observed_a = np.ones(

        N_BLOCKS,

        dtype=np.int64

    )

    observed_b = np.full(

        N_BLOCKS,

        4,

        dtype=np.int64

    )

    for _ in range(40):

        first.update(

            previous,

            observed_a

        )

        second.update(

            previous,

            observed_b

        )

    first.validate_memory()

    second.validate_memory()

    prediction_a = first.predict(

        previous

    )

    prediction_b = second.predict(

        previous

    )

    require(

        np.max(

            np.abs(

                prediction_a -

                prediction_b

            )

        ) > 1.0e-9,

        "Telegram istorijskih rezultata ne menja predikciju."

    )


# =====================================================================
# PROVERA HRONOLOGIJE
# =====================================================================

def check_temporal_causality(

    configuration,

    evolution,

    teleportation

):

    encoded = np.zeros(

        (30, N_NUMBERS),

        dtype=np.uint8

    )

    for row in range(len(encoded)):

        indices = (

            np.arange(DRAW_SIZE) +

            3 * row

        ) % N_NUMBERS

        encoded[row, indices] = 1

    changed = encoded.copy()

    changed[16:] = np.roll(

        changed[16:],

        shift=5,

        axis=1

    )

    original_codes = encode_block_patterns(

        encoded

    )

    changed_codes = encode_block_patterns(

        changed

    )

    first = QuantumMemoryModel(

        configuration,

        evolution=evolution,

        teleportation=teleportation

    )

    second = QuantumMemoryModel(

        configuration,

        evolution=evolution,

        teleportation=teleportation

    )

    for position in range(16):

        first_prediction = first.predict(

            original_codes[position]

        )

        second_prediction = second.predict(

            changed_codes[position]

        )

        require(

            np.allclose(

                first_prediction,

                second_prediction,

                atol=1.0e-12,

                rtol=0.0

            ),

            "Buduca kola uticu na raniju predikciju."

        )

        first.update(

            original_codes[position],

            original_codes[position + 1]

        )

        second.update(

            changed_codes[position],

            changed_codes[position + 1]

        )


# =====================================================================
# EGZAKTNA PROVERA NORMALIZACIJE I MAP
# =====================================================================

def check_normalization_and_map():

    probabilities = np.array(

        [

            [1, 2, 3, 5, 7, 11, 13, 23],

            [3, 2, 7, 5, 11, 19, 13, 17],

            [4, 3, 11, 7, 13, 5, 17, 9],

            [9, 5, 2, 11, 3, 13, 7, 4]

        ],

        dtype=np.float64

    )

    probabilities /= probabilities.sum(

        axis=1,

        keepdims=True

    )

    cardinality = 6

    calculated = float(

        exact_cardinality_mass(

            probabilities,

            cardinality

        )[0]

    )

    brute_mass = 0.0

    total_mass = 0.0

    brute_best = -math.inf

    brute_marginals = np.zeros(

        12,

        dtype=np.float64

    )

    for codes in itertools.product(

        range(8),

        repeat=4

    ):

        probability = 1.0

        combination = []

        for group, code in enumerate(

            codes

        ):

            probability *= float(

                probabilities[

                    group,

                    code

                ]

            )

            for position, bit in enumerate(

                PATTERNS[code]

            ):

                if bit == 1:

                    combination.append(

                        3 * group +

                        position +

                        1

                    )

        total_mass += probability

        if len(combination) != cardinality:

            continue

        brute_mass += probability

        for number in combination:

            brute_marginals[

                number - 1

            ] += probability

        if maximum_run(combination) > 4:

            continue

        brute_best = max(

            brute_best,

            probability

        )

    require(

        abs(total_mass - 1.0) < 1.0e-10,

        "Ukupna kontrolna raspodela nije normalizovana."

    )

    require(

        abs(

            calculated -

            brute_mass

        ) < 1.0e-10,

        "Normalizacija se ne slaze sa enumeracijom."

    )

    solution = exact_global_map(

        probabilities,

        cardinality,

        4

    )

    require(

        abs(

            math.exp(solution.log_joint) -

            brute_best

        ) < 1.0e-12,

        "Globalni MAP se ne slaze sa enumeracijom."

    )

    brute_marginals /= brute_mass

    calculated_marginals = conditional_marginals(

        probabilities,

        cardinality

    )

    require(

        np.allclose(

            calculated_marginals,

            brute_marginals,

            atol=1.0e-10,

            rtol=0.0

        ),

        "Uslovne margine se ne slazu sa enumeracijom."

    )

    all_masses = []

    for count in range(13):

        value = exact_cardinality_mass(

            probabilities,

            count

        )[0]

        all_masses.append(

            float(value)

        )

    require(

        abs(

            sum(all_masses) - 1.0

        ) < 1.0e-10,

        "Zbir masa svih kardinaliteta nije jedan."

    )


# =====================================================================
# GR ANICNI SLUCAJEVI
# =====================================================================

def check_boundary_cases():

    empty = np.zeros(

        (3, 8),

        dtype=np.float64

    )

    empty[:, 0] = 1.0

    full = np.zeros_like(

        empty

    )

    full[:, 7] = 1.0

    empty_mass = exact_cardinality_mass(

        empty,

        0

    )[0]

    full_mass = exact_cardinality_mass(

        full,

        9

    )[0]

    impossible_mass = exact_cardinality_mass(

        empty,

        7

    )[0]

    require(

        abs(empty_mass - 1.0) < 1.0e-12,

        "Pogresna masa praznog stanja."

    )

    require(

        abs(full_mass - 1.0) < 1.0e-12,

        "Pogresna masa punog stanja."

    )

    require(

        abs(impossible_mass) < 1.0e-12,

        "Nemoguce stanje ima pozitivnu masu."

    )

    transitions = build_run_transitions(

        MAX_CONSECUTIVE

    )

    require(

        transitions[3, 3] == -1,

        "Nije detektovan niz od pet brojeva."

    )


def run_internal_checks():

    configuration = CONFIGURATIONS[2]

    evolution = QuantumResourceEvolution(

        configuration

    )

    teleportation = QuantumTeleportation(

        configuration

    )

    check_ideal_teleportation(

        teleportation

    )

    check_direct_transfer(

        teleportation

    )

    check_bell_phase_resources(

        teleportation

    )

    check_resource_evolution(

        evolution

    )

    check_memory_response(

        configuration,

        evolution,

        teleportation

    )

    check_temporal_causality(

        configuration,

        evolution,

        teleportation

    )

    check_normalization_and_map()

    check_boundary_cases()


# =====================================================================
# REZULTATI
# =====================================================================

@dataclass
class DatasetResult:

    path: Path

    validation_nll: float

    test_nll: float

    ideal_test_nll: float

    configuration: QuantumConfiguration

    prediction: NextPrediction

    data_signature: str

    memory_signature: str


# =====================================================================
# OBRADA JEDNOG CSV FAJLA
# =====================================================================

def process_dataset(path):

    print()

    print(

        path.name,

        flush=True

    )

    draws = load_csv(

        path

    )

    encoded = encode_draws(

        draws

    )

    codes = encode_block_patterns(

        encoded

    )

    transitions = len(codes) - 1

    train_end = int(

        transitions *

        TRAIN_FRACTION

    )

    validation_end = int(

        transitions *

        (

            TRAIN_FRACTION +

            VALIDATION_FRACTION

        )

    )

    require(

        0 < train_end < validation_end < transitions,

        "Neispravna hronoloska podela."

    )

    # =============================================================
    # 1. VALIDACIJA
    # =============================================================

    (

        configuration,

        validation_nll,

        validation_scores

    ) = select_configuration(

        codes,

        train_end,

        validation_end

    )

    print(

        f"VALIDACIJA | NLL {validation_nll:.8f}",

        flush=True

    )

    # =============================================================
    # 2. NEZAVISNI HRONOLOSKI TEST
    # =============================================================
    #
    # Parametri kvantnog kola su izabrani pre testa.
    #
    # Test se sprovodi hronoloski.
    #
    # Svaki stvarni rezultat menja memoriju samo nakon
    # formiranja njegove predikcije.
    #
    # =============================================================

    sequence = run_sequence(

        codes,

        configuration,

        start_scoring=validation_end,

        stop_transition=transitions,

        include_reference=True

    )

    test_targets = codes[

        validation_end + 1:

    ]

    test_nll = conditional_nll(

        sequence.probabilities,

        test_targets

    )

    ideal_test_nll = conditional_nll(

        sequence.ideal_probabilities,

        test_targets

    )

    print(

        f"TEST       | NLL {test_nll:.8f}",

        flush=True

    )

    # =============================================================
    # 3. ZAVRSNA KVANTNA MEMORIJA
    # =============================================================
    #
    # Poslednje stanje sadrzi sve raspolozive
    # istorijske prelaze za izabranu konfiguraciju.
    #
    # =============================================================

    final_model = sequence.model

    require(

        final_model.transitions == transitions,

        "Zavrsna memorija nije obradila celu istoriju."

    )

    final_model.validate_memory()

    # =============================================================
    # 4. NEXT
    # =============================================================

    prediction = predict_next(

        final_model,

        codes[-1]

    )

    print(

        "NEXT       | " +

        format_combination(

            prediction.combination

        ),

        flush=True

    )

    # =============================================================
    # DETALJNA DIJAGNOSTIKA
    # =============================================================

    if DETAILS:

        print()

        print(

            f"Istorijska kola: {len(draws)}"

        )

        print(

            f"Istorijski prelazi: {transitions}"

        )

        print(

            f"Trening: {train_end}"

        )

        print(

            f"Validacija: {validation_end - train_end}"

        )

        print(

            f"Test: {transitions - validation_end}"

        )

        print()

        print("KVANTNA KONFIGURACIJA")

        print(

            f"Interaction: "

            f"{configuration.interaction:.8f}"

        )

        print(

            f"Phase: "

            f"{configuration.phase:.8f}"

        )

        print(

            f"Entanglement: "

            f"{configuration.entanglement:.8f}"

        )

        print(

            f"Payload shift: "

            f"{configuration.payload_shift:.8f}"

        )

        print()

        print("TELEPORTACIONI RESURSI")

        print(

            f"Kvantne memorije: "

            f"{N_BLOCKS * N_CONTEXTS}"

        )

        print(

            f"Memorijski kubiti: "

            f"{MEMORY_QUBITS}"

        )

        print(

            f"Teleportacioni kubiti: "

            f"{TELEPORTATION_QUBITS}"

        )

        print(

            f"Bellovi parovi po grupi: "

            f"{BLOCK_WIDTH}"

        )

        selected = final_model.selected_memory(

            codes[-1]

        )

        ideal_overlap = np.abs(

            selected[:, 0]

        ) ** 2

        print(

            f"Srednji preklop sa idealnim resursom: "

            f"{ideal_overlap.mean():.12f}"

        )

        print()

        print("POREDJENJE TELEPORTACIJE")

        print(

            f"Idealna     | NLL "

            f"{ideal_test_nll:.10f}"

        )

        print(

            f"Adaptivna   | NLL "

            f"{test_nll:.10f}"

        )

        print(

            f"Razlika NLL | "

            f"{ideal_test_nll - test_nll:+.10f}"

        )

        print()

        print("NEXT NORMALIZACIJA")

        print(

            f"Z7: "

            f"{prediction.normalizer:.12e}"

        )

        print(

            f"NEXT P: "

            f"{prediction.probability:.14e}"

        )

        print(

            f"NEXT log P: "

            f"{prediction.log_probability:.12f}"

        )

        print()

        print("NEXT KVANTNI OBRASCI")

        for group, code in enumerate(

            prediction.pattern_codes

        ):

            start = (

                group * BLOCK_WIDTH + 1

            )

            stop = (

                start + BLOCK_WIDTH - 1

            )

            pattern = "".join(

                str(int(bit))

                for bit in PATTERNS[code]

            )

            probability = (

                prediction.probabilities[

                    group,

                    code

                ]

            )

            print(

                f"{start:02d}-{stop:02d} | "

                f"{pattern} | "

                f"P={probability:.10f}"

            )

        print()

        print("NEXT USLOVNE MARGINE")

        for number, marginal in enumerate(

            prediction.marginals,

            1

        ):

            print(

                f"{number:02d} | "

                f"P={marginal:.10f}"

            )

        print()

        print("VALIDACIJA KVANTNIH KANALA")

        for candidate, score in validation_scores:

            print(

                f"G={candidate.interaction:.4f} | "

                f"F={candidate.phase:.4f} | "

                f"E={candidate.entanglement:.4f} | "

                f"P={candidate.payload_shift:.4f} | "

                f"NLL={score:.10f}"

            )

    data_signature = make_signature(

        encoded

    )

    memory_signature = make_signature(

        final_model.memory,

        prediction.probabilities,

        codes[-1]

    )

    return DatasetResult(

        path=path,

        validation_nll=validation_nll,

        test_nll=test_nll,

        ideal_test_nll=ideal_test_nll,

        configuration=configuration,

        prediction=prediction,

        data_signature=data_signature,

        memory_signature=memory_signature

    )


# =====================================================================
# PROVERA ISTIH NEXT REZULTATA
# =====================================================================

def verify_duplicate_predictions(results):

    for first, second in itertools.combinations(

        results,

        2

    ):

        a = first.prediction

        b = second.prediction

        if a.combination != b.combination:

            continue

        print()

        print("PROVERA ISTOG NEXT REZULTATA")

        print(first.path.name)

        print(second.path.name)

        if first.data_signature == second.data_signature:

            print(

                "Upozorenje: identicni ulazni podaci."

            )

            continue

        if first.memory_signature == second.memory_signature:

            print(

                "Upozorenje: razliciti ulazi daju identicnu memoriju."

            )

            continue

        first_recheck = exact_global_map(

            a.probabilities,

            DRAW_SIZE,

            MAX_CONSECUTIVE

        )

        second_recheck = exact_global_map(

            b.probabilities,

            DRAW_SIZE,

            MAX_CONSECUTIVE

        )

        require(

            first_recheck.combination ==

            a.combination,

            "Prvi MAP rezultat nije ponovljiv."

        )

        require(

            second_recheck.combination ==

            b.combination,

            "Drugi MAP rezultat nije ponovljiv."

        )

        distribution_difference = float(

            np.max(

                np.abs(

                    a.probabilities -

                    b.probabilities

                )

            )

        )

        marginal_difference = float(

            np.max(

                np.abs(

                    a.marginals -

                    b.marginals

                )

            )

        )

        if distribution_difference < 1.0e-12:

            print(

                "Upozorenje: identicne teleportacione raspodele."

            )

        elif marginal_difference < 1.0e-12:

            print(

                "Razlicite raspodele imaju iste uslovne margine."

            )

        else:

            print(

                "Razliciti Bellovi resursi daju isti MAP maksimum."

            )

        if DETAILS:

            print(

                f"Razlika raspodela: "

                f"{distribution_difference:.12e}"

            )

            print(

                f"Razlika margina: "

                f"{marginal_difference:.12e}"

            )


# =====================================================================
# MAIN
# =====================================================================

def main():

    print(LINE)

    print("Quantum Teleportation V2")

    print("104 Quantum Memories | Coherent Bell Resources")

    print("Qiskit 9 Qubits | Three-Qubit Teleportation")

    print("Exact Born Distribution | Exact Global MAP")

    print(

        LINE,

        flush=True

    )

    files = resolve_files()

    if RUN_INTERNAL_CHECKS:

        run_internal_checks()

    results = []

    for path in files:

        result = process_dataset(

            path

        )

        results.append(

            result

        )

    verify_duplicate_predictions(

        results

    )

    print()

    print(LINE)


# =====================================================================
# ENTRY POINT
# =====================================================================

if __name__ == "__main__":

    main()



"""
==================================================================
Quantum Teleportation V2
104 Quantum Memories | Coherent Bell Resources
Qiskit 9 Qubits | Three-Qubit Teleportation
Exact Born Distribution | Exact Global MAP
==================================================================

loto7_4740_k101.csv
VALIDACIJA | NLL 16.54970379
TEST       | NLL 16.54896607
NEXT       | 01 07 10 13 15 18 31

loto7_4740_k101_loto_2992.csv
VALIDACIJA | NLL 16.54854427
TEST       | NLL 16.54902344
NEXT       | 10 12 16 17 24 29 31

loto7_4740_k101_loto_plus_1748.csv
VALIDACIJA | NLL 16.55129279
TEST       | NLL 16.54750745
NEXT       | 01 07 10 13 15 18 31

PROVERA ISTOG NEXT REZULTATA
loto7_4740_k101.csv
loto7_4740_k101_loto_plus_1748.csv
Razliciti Bellovi resursi daju isti MAP maksimum.

==================================================================
"""



"""
Nema klasičnog ML prediktora.  
"""
