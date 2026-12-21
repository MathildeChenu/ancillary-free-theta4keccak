# ancillary-free-theta4keccak
An ancillary-free quantum implementation of the Keccak f(1600) theta function for SHA-3 

## Qarton implementation of the theta function from Keccak-f(1600) for SHA-3
The qarton_implementation folder contains the files needed to verify the correctness of the solution provided, as well as the gates and depth count. 
The implementation uses the qarton library (https://capsule.gitlabpages.inria.fr/qarton/tutorial/quickstart.html).

To run the test, simply run the qarton_keccak_quantum.py file, ideally in a python3 virtual environment.  
The code runs two different versions of theta: the first one is an ancillary-free implementation using only the 1600 required to represent the internal state of the hash function ; the second test uses one ancillary qubit, and shows that while this reduces the number of gates, it also increases the depth of the circuit. 

## How the solution was found
The Jupyter notebook contains the code used to find the ancillary-free implementation for the theta function.  
