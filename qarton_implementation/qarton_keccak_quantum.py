import random
from qarton.circuit import (
    InPlaceCircuit,
    BackendSpecifier,
    Circuit,
    EmptyBackendSpecifier,
    PriorityBackends,
    UInt,
    UIntType,
    ResourceReporter
)
from qarton.circuit.bit_vector import BitVector
from qarton.circuit.register import BitVectorType
from qarton.circuit.transformations import Decompose
from qarton.arithmetic import CDKMAdder

from qarton_keccak_classic import *
from steps_theta_git import *


class AddParity(InPlaceCircuit):
    """ Computes the parity of the column at column_index 
    and adds it to the qubits of the column at target_column"""
    
    def __init__(self, n: int, source_column: int, target_column: int) -> None:
        super().__init__()

        self.n = n
        self.source_column = source_column
        self.target_column = target_column

        r = self.add_input_output(BitVectorType(n))

        slice_nb = (source_column//5)
        first_qubit_index_in_column = slice_nb*25 + (source_column%5)
        for i in range(5):
            for j in range(5):
                #self.cx(r[5*j + source_column], r[5*i + target_column])
                self.cx(r[5*j + first_qubit_index_in_column], r[5*i + (target_column//5)*25 + (target_column%5)])

class Theta(InPlaceCircuit):
    """Computes the theta circuit on the internal state. 
    In-place computation, no ancillary qubit.
    Elements in steps have the following format ([source_column_index, target_column_index], cost, [operations])
    At each step, the sum of the parity of the columns in operations in equal to the parity of the initial source_columm_index"""

    def __init__(self, n: int, steps) -> None:
        super().__init__()

        self.n = n
        self.steps = steps

        r = self.add_input_output(BitVectorType(n))

        for (source_target_columns, cost, operations) in steps:
            target_column = source_target_columns[1]
            for source_column in operations:
                _ = self.append(AddParity(self.n, source_column, target_column), r)

class AddParityAncillary(Circuit):
    """ Computes the parity of the source_column, stores it in the ancillary qubit 
    and adds it to the qubits of the column at target_column before uncomputing the ancillary"""
    
    def __init__(self, n: int, source_column: int, target_column: int) -> None:
        super().__init__()

        self.n = n
        self.source_column = source_column
        self.target_column = target_column

        r = self.add_input_output(BitVectorType(n))
        a = self.get_anc(1)

        slice_nb = (source_column//5)
        first_qubit_index_in_column = slice_nb*25 + (source_column%5)
        for j in range(5):
            self.cx(r[5*j + first_qubit_index_in_column], a[0])
        for i in range(5):
            self.cx(a[0], r[5*i + (target_column//5)*25 + (target_column%5)])
        for j in range(5):
            self.cx(r[5*j + first_qubit_index_in_column], a[0])
        self.assert_anc(a)

class ThetaAncillary(Circuit):
    """Computes the theta circuit on the internal state. 
    In-place computation, no ancillary qubit.
    Elements in steps have the following format ([source_column_index, target_column_index], cost, [operations])
    At each step, the sum of the parity of the columns in operations in equal to the parity of the initial source_columm_index"""

    def __init__(self, n: int, steps) -> None:
        super().__init__()

        self.n = n
        self.steps = steps

        r = self.add_input_output(BitVectorType(n))

        for (source_target_columns, cost, operations) in steps:
            target_column = source_target_columns[1]
            for source_column in operations:
                _ = self.append(AddParityAncillary(self.n, source_column, target_column), r)

def test_theta() -> None:
    nb_qubits = 1600
    nb_tests = 5
    steps = select_steps(nb_qubits)

    for i in range(nb_tests):
        l = [random.getrandbits(1) for i in range(nb_qubits)]

        # CLASSIC COMPUTATION
        l_uint64 = bit_list_to_uint64_list(l)
        state = Keccak(l_uint64)
        state.Theta_classic()
        cres_bv = BitVector(uint64_list_to_bit_list(state.state))

        # QARTON COMPUTATION
        qc = Theta(nb_qubits, steps)
        qres_bv = qc.simulate(BitVector(l))
        assert qres_bv == cres_bv

    print("\nTest Theta is successful.")
    r = ResourceReporter(qc)    
    print("Nb qubits: ", r.nbr_bits())
    print("CX Gate count: ", r.cx_count())
    print("Depth: ", Decompose(qc).depth())

def test_add_parity(nb_qubits) -> None:
    nb_tests = 10

    for i in range(nb_tests):
        l = [random.getrandbits(1) for i in range(nb_qubits)]
        source_column = random.randrange(0, nb_qubits//5)
        target_column = random.randrange(0, nb_qubits//5)
        while target_column == source_column:
            target_column = random.randrange(0, 5)

        # QARTON COMPUTATION
        qc1 = AddParity(nb_qubits, source_column, target_column)
        qres_bv = qc1.simulate(BitVector(l))

        # QARTON ANCILLARY COMPUTATION
        qc2 = AddParityAncillary(nb_qubits, source_column, target_column)
        ares_bv = qc2.simulate(BitVector(l))

        assert qres_bv == ares_bv

    print("\nTest AddParity is successful.")
    r = ResourceReporter(qc1)    
    print("Nb qubits: ", r.nbr_bits())
    print("CX Gate count: ", r.cx_count())
    print("Depth: ", qc1.depth())
    print("Depth decomposed: ", Decompose(qc1).depth())
    r = ResourceReporter(qc2)    
    print("Nb qubits: ", r.nbr_bits())
    print("CX Gate count: ", r.cx_count())
    print("Depth: ", Decompose(qc2).depth())

def test_theta_ancillary() -> None:
    nb_qubits = 1600
    nb_tests = 5
    steps = select_steps(nb_qubits)

    for i in range(nb_tests):
        l = [random.getrandbits(1) for i in range(nb_qubits)]

        # CLASSIC COMPUTATION
        l_uint64 = bit_list_to_uint64_list(l)
        state = Keccak(l_uint64)
        state.Theta_classic()
        cres_bv = BitVector(uint64_list_to_bit_list(state.state))

        # QARTON COMPUTATION
        qc = ThetaAncillary(nb_qubits, steps)
        qres_bv = qc.simulate(BitVector(l))
        assert qres_bv == cres_bv

    print("\nTest Theta_ancillary is successful.")
    r = ResourceReporter(qc)    
    print("Nb qubits: ", r.nbr_bits())
    print("CX Gate count: ", r.cx_count())
    print("Depth: ", Decompose(qc).depth())

if __name__ == "__main__":
    "Testing the correctness of the ancillary free implementation for theta:"
    test_theta()
    "\nComparing with the implementation using one ancillary qubit:"
    #test_add_parity(1600)
    test_theta_ancillary()
