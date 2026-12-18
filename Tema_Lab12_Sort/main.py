from biblioteca.coordinator import ApplicationCoordinator
from biblioteca.teste import run_all_tests

def main():
    run_all_tests()
    # Inlocuieste instructiunea din paranteza pentru a schimba modul de stocare a datelor, "file" sau "memory"
    coordinator=ApplicationCoordinator("file")
    coordinator.run()
main()