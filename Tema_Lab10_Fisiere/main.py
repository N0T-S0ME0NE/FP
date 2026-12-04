from biblioteca.coordinator import ApplicationCoordinator
from biblioteca.teste import run_all_tests

def main():
    run_all_tests()
    coordinator=ApplicationCoordinator("file")
    coordinator.run()
main()