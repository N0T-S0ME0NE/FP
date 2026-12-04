import json
import os
import tempfile
import unittest
from unittest.mock import patch
from .domeniu import (ValidationError,create_book,create_client,create_rental,validate_id,validate_text,validate_name,validate_cnp)
from .repository import RepositoryError,BookRepository,ClientRepository,RentalRepository
from .repository_fisier import (BookFileRepository,ClientFileRepository,RentalFileRepository,read_lines,write_lines)
from .coordinator import SettingsError,DEFAULT_SETTINGS,read_settings,create_controller
from .controller import BOOK_TYPES,Controller,ControllerError,generate_author,top_count
from .interfata import Console

# CNP-uri valide folosite în teste
CNP1="5031114121014"
CNP2="6040308402156"
CNP3="1980723354322"

def make_controller():
    return Controller(BookRepository(),ClientRepository(),RentalRepository())

def make_filled_controller():
    controller=make_controller()
    controller.add_book(1,"Ion","Roman rural","Liviu Rebreanu")
    controller.add_book(2,"Baltagul","Roman despre un cioban","Mihail Sadoveanu")
    controller.add_client(1,"Popescu Ion",CNP1)
    controller.add_client(2,"Ionescu Maria",CNP2)
    return controller

def make_report_controller():
    controller=make_controller()
    controller.add_book(1,"Ion","Roman rural","Liviu Rebreanu")
    controller.add_book(2,"Baltagul","Roman despre un cioban","Mihail Sadoveanu")
    controller.add_book(3,"Alta","Descriere","Autor")
    controller.add_client(1,"Popescu Ion",CNP1)
    controller.add_client(2,"Ionescu Maria",CNP2)
    controller.add_client(3,"Zamfir Ana",CNP3)
    controller.rent_book(1,1)
    controller.return_book(1)
    controller.rent_book(2,1)
    controller.return_book(1)
    controller.rent_book(1,2)
    controller.return_book(2)
    controller.rent_book(1,1)
    controller.rent_book(2,2)
    return controller

class TestDomeniu(unittest.TestCase):

    def test_validate_id(self):
        validate_id(1)
        validate_id(5000)
        self.assertRaises(ValidationError, validate_id, 0)
        self.assertRaises(ValidationError, validate_id, -3)
        self.assertRaises(ValidationError, validate_id, 2.5)
        self.assertRaises(ValidationError, validate_id, "7")
        self.assertRaises(ValidationError, validate_id, True)

    def test_validate_text(self):
        validate_text("Ion","Titlul",10)
        validate_text("  Ion  ","Titlul",3)
        self.assertRaises(ValidationError, validate_text, "", "Titlul", 10)
        self.assertRaises(ValidationError, validate_text, "   ", "Titlul", 10)
        self.assertRaises(ValidationError, validate_text, 5, "Titlul", 10)
        self.assertRaises(ValidationError, validate_text, "abcd", "Titlul", 3)

    def test_validate_name(self):
        validate_name("Popescu Ion")
        validate_name("Ionescu Maria-Elena")
        self.assertRaises(ValidationError, validate_name, "")
        self.assertRaises(ValidationError, validate_name, "Popescu 2")
        self.assertRaises(ValidationError, validate_name, "Ion!")
        self.assertRaises(ValidationError, validate_name, "-")

    def test_validate_cnp(self):
        validate_cnp(CNP1)
        validate_cnp(CNP2)
        self.assertRaises(ValidationError, validate_cnp, "123")
        self.assertRaises(ValidationError, validate_cnp, "50311141210145")
        self.assertRaises(ValidationError, validate_cnp, "503111412101a")
        self.assertRaises(ValidationError, validate_cnp, 5031114121014)
        self.assertRaises(ValidationError, validate_cnp, "5033114121014")
        self.assertRaises(ValidationError, validate_cnp, "5030014121014")
        self.assertRaises(ValidationError, validate_cnp, "0031114121014")
        self.assertRaises(ValidationError, validate_cnp, "5031114121015")

    def test_create_book(self):
        book=create_book(1,"  Ion  ","Roman","Liviu Rebreanu")
        self.assertEqual(book.get_id(), 1)
        self.assertEqual(book.get_title(), "Ion")
        self.assertEqual(book.get_description(), "Roman")
        self.assertEqual(book.get_author(), "Liviu Rebreanu")
        self.assertRaises(ValidationError, create_book, 0, "Ion", "Roman", "Liviu Rebreanu")
        self.assertRaises(ValidationError, create_book, 1, "", "Roman", "Liviu Rebreanu")
        self.assertRaises(ValidationError, create_book, 1, "Ion", "", "Liviu Rebreanu")
        self.assertRaises(ValidationError, create_book, 1, "Ion", "Roman", "  ")
        self.assertRaises(ValidationError, create_book, 1, "a"*101, "Roman", "Liviu Rebreanu")

    def test_create_client(self):
        client=create_client(2,"  Popescu Ion ",CNP1)
        self.assertEqual(client.get_id(), 2)
        self.assertEqual(client.get_name(), "Popescu Ion")
        self.assertEqual(client.get_cnp(), CNP1)
        self.assertRaises(ValidationError, create_client, -1, "Popescu Ion", CNP1)
        self.assertRaises(ValidationError, create_client, 2, "", CNP1)
        self.assertRaises(ValidationError, create_client, 2, "Popescu Ion", "123")

    def test_create_rental(self):
        rental=create_rental(1,2)
        self.assertEqual(rental.get_client_id(), 1)
        self.assertEqual(rental.get_book_id(), 2)
        self.assertFalse(rental.is_returned())
        rental.mark_returned()
        self.assertTrue(rental.is_returned())
        self.assertRaises(ValidationError, create_rental, 0, 2)
        self.assertRaises(ValidationError, create_rental, 1, -2)

class TestRepository(unittest.TestCase):

    def test_repository_add(self):
        repo=BookRepository()
        self.assertEqual(repo.size(), 0)
        repo.add(create_book(1,"Ion","Roman","Liviu Rebreanu"))
        repo.add(create_book(2,"Baltagul","Roman","Mihail Sadoveanu"))
        self.assertEqual(repo.size(), 2)
        self.assertRaises(RepositoryError, repo.add, create_book(1,"Alta","Alta","Altul"))
        self.assertEqual(repo.size(), 2)

    def test_repository_find_and_get_all(self):
        repo=BookRepository()
        book=create_book(1,"Ion","Roman","Liviu Rebreanu")
        repo.add(book)
        self.assertIs(repo.find_by_id(1), book)
        self.assertIsNone(repo.find_by_id(2))
        books=repo.get_all()
        self.assertEqual(books, [book])
        books.append(create_book(2,"Baltagul","Roman","Mihail Sadoveanu"))
        self.assertEqual(repo.size(), 1)

    def test_client_repository(self):
        repo=ClientRepository()
        client=create_client(1,"Popescu Ion",CNP1)
        repo.add(client)
        self.assertIs(repo.find_by_cnp(CNP1), client)
        self.assertIsNone(repo.find_by_cnp(CNP2))
        self.assertRaises(RepositoryError, repo.add, create_client(1,"Ionescu Maria",CNP2))
        self.assertRaises(RepositoryError, repo.add, create_client(2,"Ionescu Maria",CNP1))
        self.assertEqual(repo.size(), 1)
        repo.add(create_client(2,"Ionescu Maria",CNP2))
        self.assertEqual(repo.size(), 2)

    def test_repository_get_remove_update(self):
        repo=BookRepository()
        book=create_book(1,"Ion","Roman","Liviu Rebreanu")
        repo.add(book)
        self.assertIs(repo.get(1), book)
        self.assertRaises(RepositoryError, repo.get, 2)
        new_book=create_book(1,"Ion (nou)","Roman nou","Liviu Rebreanu")
        repo.update(new_book)
        self.assertIs(repo.get(1), new_book)
        self.assertEqual(repo.size(), 1)
        self.assertRaises(RepositoryError, repo.update, create_book(2,"Alta","Alta","Altul"))
        self.assertIs(repo.remove(1), new_book)
        self.assertEqual(repo.size(), 0)
        self.assertRaises(RepositoryError, repo.remove, 1)

    def test_client_repository_update(self):
        repo=ClientRepository()
        repo.add(create_client(1,"Popescu Ion",CNP1))
        repo.add(create_client(2,"Ionescu Maria",CNP2))
        repo.update(create_client(1,"Popescu Ioan",CNP1))
        self.assertEqual(repo.get(1).get_name(), "Popescu Ioan")
        repo.update(create_client(1,"Popescu Ioan",CNP3))
        self.assertEqual(repo.get(1).get_cnp(), CNP3)
        self.assertRaises(RepositoryError, repo.update, create_client(1,"Popescu Ioan",CNP2))
        self.assertRaises(RepositoryError, repo.update, create_client(7,"Vasilescu Ana",CNP1))
        self.assertEqual(repo.get(1).get_cnp(), CNP3)

    def test_book_search(self):
        repo=BookRepository()
        repo.add(create_book(1,"Ion","Roman rural","Liviu Rebreanu"))
        repo.add(create_book(12,"Baltagul","Roman","Mihail Sadoveanu"))
        self.assertEqual(len(repo.search("ion")), 1)
        self.assertEqual(repo.search(" REBREANU ")[0].get_id(), 1)
        self.assertEqual(len(repo.search("a")), 2)
        self.assertEqual(repo.search("12")[0].get_title(), "Baltagul")
        self.assertEqual(repo.search("roman"), [])
        self.assertEqual(repo.search("xyz"), [])

    def test_client_search(self):
        repo=ClientRepository()
        repo.add(create_client(1,"Popescu Ion",CNP1))
        repo.add(create_client(2,"Ionescu Maria",CNP2))
        self.assertEqual(len(repo.search("ion")), 2)
        self.assertEqual(repo.search("POPESCU")[0].get_id(), 1)
        self.assertEqual(repo.search(CNP2)[0].get_id(), 2)
        self.assertEqual(repo.search("604")[0].get_id(), 2)
        self.assertIn(repo.get(2), repo.search("2"))
        self.assertEqual(repo.search("xyz"), [])

    def test_rental_repository(self):
        repo=RentalRepository()
        self.assertEqual(repo.get_active(), [])
        first=create_rental(1,10)
        second=create_rental(1,11)
        third=create_rental(2,12)
        repo.add(first)
        repo.add(second)
        repo.add(third)
        self.assertIs(repo.find_active_by_book(10), first)
        self.assertIsNone(repo.find_active_by_book(99))
        self.assertEqual(len(repo.get_active_by_client(1)), 2)
        first.mark_returned()
        self.assertIsNone(repo.find_active_by_book(10))
        self.assertEqual(len(repo.get_active()), 2)
        self.assertEqual(len(repo.get_all()), 3)
        repo.remove_by_book(10)
        self.assertEqual(len(repo.get_all()), 2)
        repo.remove_by_client(1)
        self.assertEqual(repo.get_all(), [third])

    def test_rental_counts(self):
        repo=RentalRepository()
        self.assertEqual(repo.count_by_book(1), 0)
        self.assertEqual(repo.count_by_client(1), 0)
        first=create_rental(1,10)
        repo.add(first)
        first.mark_returned()
        repo.add(create_rental(2,10))
        repo.add(create_rental(1,11))
        self.assertEqual(repo.count_by_book(10), 2)
        self.assertEqual(repo.count_by_book(11), 1)
        self.assertEqual(repo.count_by_book(99), 0)
        self.assertEqual(repo.count_by_client(1), 2)
        self.assertEqual(repo.count_by_client(2), 1)

class TestController(unittest.TestCase):

    def test_add_book(self):
        controller=make_controller()
        book=controller.add_book(1,"Ion","Roman","Liviu Rebreanu")
        self.assertEqual(book.get_title(), "Ion")
        self.assertEqual(len(controller.get_books()), 1)
        self.assertRaises(ValidationError, controller.add_book, 0, "Ion", "Roman", "Liviu Rebreanu")
        self.assertRaises(RepositoryError, controller.add_book, 1, "Alta", "Alta", "Altul")
        self.assertEqual(len(controller.get_books()), 1)

    def test_add_client(self):
        controller=make_controller()
        client=controller.add_client(1,"Popescu Ion",CNP1)
        self.assertEqual(client.get_name(), "Popescu Ion")
        self.assertEqual(len(controller.get_clients()), 1)
        self.assertRaises(ValidationError, controller.add_client, 2, "Ionescu Maria", "123")
        self.assertRaises(RepositoryError, controller.add_client, 2, "Ionescu Maria", CNP1)
        self.assertRaises(RepositoryError, controller.add_client, 1, "Ionescu Maria", CNP2)
        self.assertEqual(len(controller.get_clients()), 1)

    def test_get_all_empty(self):
        controller=make_controller()
        self.assertEqual(controller.get_books(), [])
        self.assertEqual(controller.get_clients(), [])

    def test_load_sample_data(self):
        controller=make_controller()
        self.assertEqual(controller.load_sample_data(5), (5,5,5))
        books=controller.get_books()
        clients=controller.get_clients()
        self.assertTrue(len(books)==len(clients)==5)
        self.assertEqual(sum(count for _,count in controller.get_most_rented_books()), 5)
        self.assertEqual(len({book.get_author() for book in books}), 5)
        self.assertEqual(len({client.get_cnp() for client in clients}), 5)
        for book in books:
            self.assertEqual(len(book.get_title().split()), 2)
            self.assertIn(book.get_description(), BOOK_TYPES)
            validate_name(book.get_author())
        for client in clients:
            validate_name(client.get_name())
            validate_cnp(client.get_cnp())
        self.assertEqual(controller.load_sample_data(0), (0,0,0))
        self.assertRaises(ValidationError, controller.load_sample_data, -1)

    def test_load_sample_data_with_existing(self):
        controller=make_controller()
        controller.add_book(3,"Altă carte","Descriere","Alt autor")
        controller.add_client(9,"Vasilescu Ana",CNP1)
        self.assertEqual(controller.load_sample_data(4), (4,4,4))
        self.assertEqual(len(controller.get_books()), 5)
        self.assertEqual(len(controller.get_clients()), 5)
        self.assertEqual(sum(count for _,count in controller.get_most_rented_books()), 4)
        self.assertTrue(min(book.get_id() for book in controller.get_books() if book.get_id()!=3)>3)
        self.assertTrue(min(client.get_id() for client in controller.get_clients() if client.get_id()!=9)>9)

    def test_load_sample_data_reuses_book_safely(self):
        controller=make_controller()
        def choose_first_except_rental_status(options):
            if options==(True,False):
                return False
            return options[0]
        with patch("biblioteca.controller.random.choice",side_effect=choose_first_except_rental_status):
            self.assertEqual(controller.load_sample_data(3), (3,3,3))
        self.assertEqual(controller.get_books()[0].get_title(), "Amurgul zorilor")
        rentals=controller.get_active_rentals()
        self.assertEqual(len(rentals), 1)
        self.assertEqual(sum(count for _,count in controller.get_most_rented_books()), 3)

    def test_console_load_sample_data_reads_count(self):
        controller=make_controller()
        console=Console(controller)
        with patch("builtins.input",return_value="2"):
            console.run_command("14")
        self.assertEqual(len(controller.get_books()), 2)
        self.assertEqual(len(controller.get_clients()), 2)
        self.assertEqual(sum(count for _,count in controller.get_most_rented_books()), 2)

    def test_get_book_and_client(self):
        controller=make_filled_controller()
        self.assertEqual(controller.get_book(1).get_title(), "Ion")
        self.assertEqual(controller.get_client(2).get_name(), "Ionescu Maria")
        self.assertRaises(RepositoryError, controller.get_book, 9)
        self.assertRaises(RepositoryError, controller.get_client, 9)
        self.assertRaises(ValidationError, controller.get_book, 0)
        self.assertRaises(ValidationError, controller.get_client, -1)

    def test_update_book(self):
        controller=make_filled_controller()
        book=controller.update_book(1,"Ion (ed. 2)","Roman rural","Liviu Rebreanu")
        self.assertEqual(book.get_title(), "Ion (ed. 2)")
        self.assertEqual(controller.get_book(1).get_title(), "Ion (ed. 2)")
        self.assertEqual(len(controller.get_books()), 2)
        self.assertRaises(ValidationError, controller.update_book, 1, "", "Roman", "Autor")
        self.assertRaises(RepositoryError, controller.update_book, 9, "Titlu", "Roman", "Autor")
        self.assertEqual(controller.get_book(1).get_title(), "Ion (ed. 2)")

    def test_update_client(self):
        controller=make_filled_controller()
        controller.update_client(1,"Popescu Ioan",CNP1)
        self.assertEqual(controller.get_client(1).get_name(), "Popescu Ioan")
        controller.update_client(1,"Popescu Ioan",CNP3)
        self.assertEqual(controller.get_client(1).get_cnp(), CNP3)
        self.assertRaises(ValidationError, controller.update_client, 1, "Popescu Ioan", "123")
        self.assertRaises(RepositoryError, controller.update_client, 1, "Popescu Ioan", CNP2)
        self.assertRaises(RepositoryError, controller.update_client, 9, "Vasilescu Ana", CNP1)

    def test_delete_book(self):
        controller=make_filled_controller()
        book=controller.delete_book(1)
        self.assertEqual(book.get_title(), "Ion")
        self.assertEqual(len(controller.get_books()), 1)
        self.assertRaises(RepositoryError, controller.delete_book, 1)
        self.assertRaises(ValidationError, controller.delete_book, 0)
        controller.rent_book(1,2)
        self.assertRaises(ControllerError, controller.delete_book, 2)
        self.assertEqual(len(controller.get_books()), 1)
        controller.return_book(2)
        controller.delete_book(2)
        self.assertEqual(controller.get_books(), [])

    def test_delete_client(self):
        controller=make_filled_controller()
        controller.rent_book(1,1)
        self.assertRaises(ControllerError, controller.delete_client, 1)
        self.assertEqual(len(controller.get_clients()), 2)
        controller.return_book(1)
        client=controller.delete_client(1)
        self.assertEqual(client.get_name(), "Popescu Ion")
        self.assertEqual(len(controller.get_clients()), 1)
        self.assertRaises(RepositoryError, controller.delete_client, 1)
        self.assertRaises(ValidationError, controller.delete_client, "1")

    def test_search(self):
        controller=make_filled_controller()
        self.assertEqual(len(controller.search_books("roman")), 0)
        self.assertEqual(controller.search_books("sado")[0].get_id(), 2)
        self.assertEqual(len(controller.search_clients("ion")), 2)
        self.assertEqual(controller.search_clients("maria")[0].get_id(), 2)
        self.assertEqual(controller.search_clients("nimic"), [])
        self.assertRaises(ValidationError, controller.search_books, "")
        self.assertRaises(ValidationError, controller.search_clients, "   ")

    def test_rent_book(self):
        controller=make_filled_controller()
        rental=controller.rent_book(1,2)
        self.assertEqual(rental.get_client_id(), 1)
        self.assertEqual(rental.get_book_id(), 2)
        self.assertEqual(len(controller.get_active_rentals()), 1)
        self.assertRaises(ControllerError, controller.rent_book, 2, 2)
        self.assertRaises(RepositoryError, controller.rent_book, 9, 1)
        self.assertRaises(RepositoryError, controller.rent_book, 1, 9)
        self.assertRaises(ValidationError, controller.rent_book, 0, 1)
        self.assertRaises(ValidationError, controller.rent_book, 1, "a")
        controller.rent_book(2,1)
        self.assertEqual(len(controller.get_active_rentals()), 2)

    def test_return_book(self):
        controller=make_filled_controller()
        self.assertRaises(ControllerError, controller.return_book, 1)
        controller.rent_book(1,1)
        rental=controller.return_book(1)
        self.assertTrue(rental.is_returned())
        self.assertEqual(controller.get_active_rentals(), [])
        self.assertRaises(ControllerError, controller.return_book, 1)
        self.assertRaises(ValidationError, controller.return_book, 0)
        controller.rent_book(2,1)
        self.assertEqual(controller.get_active_rentals()[0].get_client_id(), 2)

    def test_delete_removes_rental_history(self):
        controller=make_filled_controller()
        controller.rent_book(1,1)
        controller.return_book(1)
        controller.delete_book(1)
        controller.add_book(1,"Alta","Alta carte","Alt autor")
        controller.rent_book(2,1)
        self.assertEqual(len(controller.get_active_rentals()), 1)

class TestRapoarte(unittest.TestCase):

    def test_top_count(self):
        self.assertEqual(top_count(0,20), 0)
        self.assertEqual(top_count(1,20), 1)
        self.assertEqual(top_count(5,20), 1)
        self.assertEqual(top_count(6,20), 2)
        self.assertEqual(top_count(10,20), 2)
        self.assertEqual(top_count(11,20), 3)
        self.assertEqual(top_count(10,50), 5)

    def test_most_rented_books(self):
        controller=make_controller()
        self.assertEqual(controller.get_most_rented_books(), [])
        controller=make_report_controller()
        books=controller.get_most_rented_books()
        self.assertEqual(len(books), 2)
        self.assertEqual(books[0][0].get_title(), "Ion")
        self.assertEqual(books[0][1], 3)
        self.assertEqual(books[1][0].get_title(), "Baltagul")
        self.assertEqual(books[1][1], 2)

    def test_most_rented_books_tie(self):
        controller=make_report_controller()
        controller.return_book(2)
        controller.rent_book(1,2)
        books=controller.get_most_rented_books()
        self.assertEqual(books[0][0].get_title(), "Baltagul")
        self.assertEqual(books[0][1], 3)
        self.assertEqual(books[1][0].get_title(), "Ion")
        self.assertEqual(books[1][1], 3)
        controller.return_book(2)
        controller.rent_book(2,2)
        books=controller.get_most_rented_books()
        self.assertEqual(books[0][0].get_title(), "Baltagul")
        self.assertEqual(books[0][1], 4)
        self.assertEqual(books[1][0].get_title(), "Ion")

    def test_clients_by_name(self):
        controller=make_controller()
        self.assertEqual(controller.get_clients_by_name(), [])
        controller=make_report_controller()
        clients=controller.get_clients_by_name()
        self.assertEqual(len(clients), 2)
        self.assertEqual(clients[0][0].get_name(), "Ionescu Maria")
        self.assertEqual(clients[0][1], 2)
        self.assertEqual(clients[0][2], 1)
        self.assertEqual(clients[1][0].get_name(), "Popescu Ion")
        self.assertEqual(clients[1][1], 3)
        self.assertEqual(clients[1][2], 1)

    def test_clients_by_rentals(self):
        controller=make_report_controller()
        clients=controller.get_clients_by_rentals()
        self.assertEqual(len(clients), 2)
        self.assertEqual(clients[0][0].get_name(), "Popescu Ion")
        self.assertEqual(clients[1][0].get_name(), "Ionescu Maria")
        controller.rent_book(3,3)
        controller.return_book(3)
        controller.rent_book(3,3)
        clients=controller.get_clients_by_rentals()
        self.assertEqual(len(clients), 3)
        self.assertEqual(clients[1][0].get_name(), "Ionescu Maria")
        self.assertEqual(clients[2][0].get_name(), "Zamfir Ana")
        controller.return_book(3)
        controller.rent_book(3,3)
        clients=controller.get_clients_by_rentals()
        self.assertEqual(clients[0][0].get_name(), "Popescu Ion")
        self.assertEqual(clients[1][0].get_name(), "Zamfir Ana")
        self.assertEqual(clients[2][0].get_name(), "Ionescu Maria")

    def test_most_active_clients(self):
        controller=make_controller()
        self.assertEqual(controller.get_most_active_clients(), [])
        controller=make_report_controller()
        top=controller.get_most_active_clients()
        self.assertEqual(len(top), 1)
        self.assertEqual(top[0][0].get_name(), "Popescu Ion")
        self.assertEqual(top[0][1], 3)

    def test_never_rented(self):
        controller=make_controller()
        self.assertEqual(controller.get_never_rented(), ([],[]))
        controller=make_filled_controller()
        books,clients=controller.get_never_rented()
        self.assertEqual([book.get_id() for book in books], [1,2])
        self.assertEqual([client.get_id() for client in clients], [1,2])
        controller.rent_book(1,1)
        books,clients=controller.get_never_rented()
        self.assertEqual([book.get_id() for book in books], [2])
        self.assertEqual([client.get_id() for client in clients], [2])
        controller.return_book(1)
        books,clients=controller.get_never_rented()
        self.assertEqual([book.get_id() for book in books], [2])
        self.assertEqual([client.get_id() for client in clients], [2])

    def test_never_rented_after_deletion(self):
        controller=make_filled_controller()
        controller.rent_book(1,1)
        controller.return_book(1)
        controller.delete_client(1)
        controller.add_client(1,"Alt Client",CNP1)
        books,clients=controller.get_never_rented()
        self.assertEqual([book.get_id() for book in books], [2])
        self.assertEqual([client.get_id() for client in clients], [2,1])

        controller.rent_book(1,1)
        controller.return_book(1)
        controller.delete_book(1)
        controller.add_book(1,"Alta","Descriere","Autor")
        books,clients=controller.get_never_rented()
        self.assertEqual([book.get_id() for book in books], [2,1])
        self.assertEqual([client.get_id() for client in clients], [2])

    def test_console_never_rented(self):
        console=Console(make_filled_controller())
        with patch("builtins.print") as print_mock:
            console.run_command("19")
        output="\n".join(str(call.args[0]) for call in print_mock.call_args_list if call.args)
        self.assertIn("Cărți care nu au fost niciodată închiriate:", output)
        self.assertIn("Ion", output)
        self.assertIn("Clienți care nu au închiriat niciodată o carte:", output)
        self.assertIn("Popescu Ion", output)

    def test_reports_from_sample_data(self):
        controller=make_controller()
        controller.load_sample_data(5)
        books=controller.get_most_rented_books()
        self.assertEqual(sum(count for _,count in books), 5)
        clients=controller.get_clients_by_name()
        self.assertEqual(sum(total for _,total,_ in clients), 5)
        clients=controller.get_clients_by_rentals()
        self.assertEqual(sum(total for _,total,_ in clients), 5)
        top=controller.get_most_active_clients()
        self.assertTrue(len(top)<=len(clients))


class TestFileRepositories(unittest.TestCase):

    def setUp(self):
        self._folder=tempfile.TemporaryDirectory()
        self.books_file=os.path.join(self._folder.name,"books.txt")
        self.clients_file=os.path.join(self._folder.name,"clients.txt")
        self.rentals_file=os.path.join(self._folder.name,"rentals.txt")

    def tearDown(self):
        self._folder.cleanup()

    def read_file(self,file_name):
        with open(file_name,"r",encoding="utf-8") as file:
            return file.read()

    def write_file(self,file_name,text):
        with open(file_name,"w",encoding="utf-8") as file:
            file.write(text)

    def test_read_write_lines(self):
        self.assertEqual(read_lines(self.books_file),[])
        write_lines(self.books_file,["a","b"])
        self.assertEqual(self.read_file(self.books_file),"a\nb\n")
        self.write_file(self.books_file,"a\n\n  \nb\n")
        self.assertEqual(read_lines(self.books_file),["a","b"])
        self.assertRaises(RepositoryError,read_lines,self._folder.name)
        self.assertRaises(RepositoryError,write_lines,self._folder.name,["a"])
        with open(self.books_file,"wb") as file:
            file.write(b"\xff\xfe\x00")
        self.assertRaises(RepositoryError,read_lines,self.books_file)

    def test_book_file_repository_new_file(self):
        repo=BookFileRepository(self.books_file)
        self.assertEqual(repo.size(),0)
        self.assertFalse(os.path.exists(self.books_file))

    def test_book_file_repository_add_update_remove(self):
        repo=BookFileRepository(self.books_file)
        repo.add(create_book(1,"Ion","Roman rural","Liviu Rebreanu"))
        repo.add(create_book(2,"Baltagul","Roman","Mihail Sadoveanu"))
        self.assertEqual(len(read_lines(self.books_file)),2)
        self.assertRaises(RepositoryError,repo.add,create_book(1,"Alta","Alta","Altul"))
        self.assertEqual(len(read_lines(self.books_file)),2)
        repo.update(create_book(1,"Ion (nou)","Roman","Liviu Rebreanu"))
        self.assertIn("Ion (nou)",self.read_file(self.books_file))
        repo.remove(2)
        self.assertEqual(len(read_lines(self.books_file)),1)
        other=BookFileRepository(self.books_file)
        self.assertEqual(other.size(),1)
        self.assertEqual(other.get(1).get_title(),"Ion (nou)")
        self.assertEqual(other.get(1).get_author(),"Liviu Rebreanu")

    def test_book_file_repository_diacritics_and_separators(self):
        repo=BookFileRepository(self.books_file)
        repo.add(create_book(1,"Șoapta; pădurii","Descriere: \"citat\" | alt text","Ștefan Țuțea"))
        other=BookFileRepository(self.books_file)
        book=other.get(1)
        self.assertEqual(book.get_title(),"Șoapta; pădurii")
        self.assertEqual(book.get_description(),"Descriere: \"citat\" | alt text")
        self.assertEqual(book.get_author(),"Ștefan Țuțea")
        self.assertIn("Ștefan Țuțea",self.read_file(self.books_file))

    def test_book_file_repository_corrupted(self):
        for text in ("nu e json\n","{\"a\":1}\n","[1,\"Ion\"]\n","[0,\"Ion\",\"Roman\",\"Autor\"]\n","[1,\"\",\"Roman\",\"Autor\"]\n",
                     "[1,\"Ion\",\"Roman\",\"Autor\"]\n[1,\"Alta\",\"Roman\",\"Alt autor\"]\n"):
            self.write_file(self.books_file,text)
            self.assertRaises(RepositoryError,BookFileRepository,self.books_file)
            self.assertEqual(self.read_file(self.books_file),text)

    def test_book_file_repository_unwritable(self):
        repo=BookFileRepository(os.path.join(self._folder.name,"inexistent","books.txt"))
        self.assertRaises(RepositoryError,repo.add,create_book(1,"Ion","Roman","Autor"))

    def test_client_file_repository(self):
        repo=ClientFileRepository(self.clients_file)
        self.assertEqual(repo.size(),0)
        repo.add(create_client(1,"Popescu Ion",CNP1))
        repo.add(create_client(2,"Ionescu Maria",CNP2))
        self.assertRaises(RepositoryError,repo.add,create_client(3,"Zamfir Ana",CNP1))
        repo.update(create_client(1,"Popescu Ioan",CNP3))
        repo.remove(2)
        other=ClientFileRepository(self.clients_file)
        self.assertEqual(other.size(),1)
        self.assertEqual(other.get(1).get_name(),"Popescu Ioan")
        self.assertEqual(other.get(1).get_cnp(),CNP3)
        self.assertIsNotNone(other.find_by_cnp(CNP3))

    def test_client_file_repository_corrupted(self):
        valid1='[1,"Popescu Ion","%s"]\n' % CNP1
        for text in ("nu e json\n","[1]\n",'[1,"Popescu Ion","123"]\n',
                     valid1+'[1,"Ionescu Maria","%s"]\n' % CNP2,
                     valid1+'[2,"Ionescu Maria","%s"]\n' % CNP1):
            self.write_file(self.clients_file,text)
            self.assertRaises(RepositoryError,ClientFileRepository,self.clients_file)

    def test_rental_file_repository(self):
        repo=RentalFileRepository(self.rentals_file)
        self.assertEqual(repo.get_all(),[])
        first=create_rental(1,10)
        repo.add(first)
        repo.add(create_rental(2,11))
        self.assertEqual(self.read_file(self.rentals_file),"[1, 10, false]\n[2, 11, false]\n")
        repo.mark_returned(first)
        self.assertEqual(read_lines(self.rentals_file)[0],"[1, 10, true]")
        other=RentalFileRepository(self.rentals_file)
        self.assertEqual(len(other.get_all()),2)
        self.assertEqual(len(other.get_active()),1)
        self.assertIsNone(other.find_active_by_book(10))
        self.assertIsNotNone(other.find_active_by_book(11))
        self.assertTrue(other.has_rented_book(10))
        self.assertTrue(other.has_client_rentals(2))
        other.remove_by_book(10)
        other.remove_by_client(2)
        self.assertEqual(read_lines(self.rentals_file),[])

    def test_rental_file_repository_corrupted(self):
        for text in ("nu e json\n","[1,2]\n","[1,2,\"nu\"]\n","[0,2,false]\n","[1,2,3]\n"):
            self.write_file(self.rentals_file,text)
            self.assertRaises(RepositoryError,RentalFileRepository,self.rentals_file)

    def make_file_controller(self):
        return Controller(BookFileRepository(self.books_file),ClientFileRepository(self.clients_file),
                          RentalFileRepository(self.rentals_file))

    def test_controller_with_files_keeps_data_between_runs(self):
        controller=self.make_file_controller()
        controller.add_book(1,"Ion","Roman rural","Liviu Rebreanu")
        controller.add_book(2,"Baltagul","Roman","Mihail Sadoveanu")
        controller.add_client(1,"Popescu Ion",CNP1)
        controller.rent_book(1,1)
        controller.return_book(1)
        controller.rent_book(1,2)
        controller.update_book(2,"Baltagul (ed. 2)","Roman","Mihail Sadoveanu")

        controller=self.make_file_controller()
        self.assertEqual(len(controller.get_books()),2)
        self.assertEqual(controller.get_book(2).get_title(),"Baltagul (ed. 2)")
        self.assertEqual(len(controller.get_active_rentals()),1)
        self.assertEqual(controller.get_most_rented_books()[0][1],1)
        self.assertRaises(ControllerError,controller.delete_book,2)

        controller.return_book(2)
        controller.delete_book(2)
        controller.delete_client(1)
        controller=self.make_file_controller()
        self.assertEqual(len(controller.get_books()),1)
        self.assertEqual(controller.get_clients(),[])
        self.assertEqual(controller.get_active_rentals(),[])

    def test_controller_with_files_sample_data(self):
        controller=self.make_file_controller()
        controller.load_sample_data(5)
        other=self.make_file_controller()
        self.assertEqual(len(other.get_books()),5)
        self.assertEqual(len(other.get_clients()),5)
        self.assertEqual(sum(count for _,count in other.get_most_rented_books()),5)

class TestCoordinator(unittest.TestCase):

    def setUp(self):
        self._folder=tempfile.TemporaryDirectory()
        self.settings_file=os.path.join(self._folder.name,"settings.properties")

    def tearDown(self):
        self._folder.cleanup()

    def write_settings(self,text):
        with open(self.settings_file,"w",encoding="utf-8") as file:
            file.write(text)

    def test_read_settings_missing_file(self):
        self.assertEqual(read_settings(self.settings_file),DEFAULT_SETTINGS)
        self.assertEqual(DEFAULT_SETTINGS["repository"],"memory")

    def test_read_settings(self):
        self.write_settings("# comentariu\n\nrepository = file\nbooks=carti.txt\n")
        settings=read_settings(self.settings_file)
        self.assertEqual(settings["repository"],"file")
        self.assertEqual(settings["books"],"carti.txt")
        self.assertEqual(settings["clients"],"clients.txt")

    def test_read_settings_invalid(self):
        self.write_settings("repository file\n")
        self.assertRaises(SettingsError,read_settings,self.settings_file)
        self.write_settings("altceva=1\n")
        self.assertRaises(SettingsError,read_settings,self.settings_file)
        self.assertRaises(SettingsError,read_settings,self._folder.name)

    def test_create_controller_memory(self):
        controller=create_controller(dict(DEFAULT_SETTINGS),self._folder.name)
        controller.add_book(1,"Ion","Roman","Autor")
        self.assertEqual(len(os.listdir(self._folder.name)),0)

    def test_create_controller_file(self):
        settings=dict(DEFAULT_SETTINGS)
        settings["repository"]="file"
        controller=create_controller(settings,self._folder.name)
        controller.add_book(1,"Ion","Roman","Autor")
        self.assertTrue(os.path.exists(os.path.join(self._folder.name,"books.txt")))
        controller=create_controller(settings,self._folder.name)
        self.assertEqual(len(controller.get_books()),1)

    def test_create_controller_invalid(self):
        settings=dict(DEFAULT_SETTINGS)
        settings["repository"]="baza_de_date"
        self.assertRaises(SettingsError,create_controller,settings)

class TestExtraWhiteBox(unittest.TestCase):

    def test_generate_author(self):
        author=generate_author(set())
        self.assertEqual(len(author.split()),2)
        from .controller import AUTHOR_FIRST_NAMES,AUTHOR_SURNAMES
        taken={first+" "+surname for first in AUTHOR_FIRST_NAMES for surname in AUTHOR_SURNAMES}
        author=generate_author(taken)
        self.assertNotIn(author,taken)
        self.assertIn("-",author)
        validate_name(author)

    def test_rental_repository_mark_returned(self):
        repo=RentalRepository()
        rental=create_rental(1,2)
        repo.add(rental)
        repo.mark_returned(rental)
        self.assertTrue(rental.is_returned())
        self.assertEqual(repo.get_active(),[])

class TestConsole(unittest.TestCase):

    def setUp(self):
        self.console=Console(make_filled_controller())

    def run_command(self,command,inputs=()):
        with patch("builtins.input",side_effect=list(inputs)),patch("builtins.print") as print_mock:
            self.console.run_command(command)
        return "\n".join(str(call.args[0]) for call in print_mock.call_args_list if call.args)

    def test_read_functions(self):
        from .interfata import read_int,read_text,read_optional
        with patch("builtins.input",return_value=" 7 "):
            self.assertEqual(read_int("n: "),7)
            self.assertEqual(read_text("t: "),"7")
        with patch("builtins.input",return_value="abc"):
            self.assertRaises(ValidationError,read_int,"n: ")
        with patch("builtins.input",return_value=""):
            self.assertEqual(read_optional("Titlu","Ion"),"Ion")
        with patch("builtins.input",return_value="Nou"):
            self.assertEqual(read_optional("Titlu","Ion"),"Nou")

    def test_print_empty_lists(self):
        from .interfata import print_books,print_clients,print_book_stats,print_client_stats
        with patch("builtins.print") as print_mock:
            print_books([])
            print_clients([])
            print_book_stats([])
            print_client_stats([])
        self.assertEqual(print_mock.call_count,4)

    def test_menu_and_invalid_command(self):
        with patch("builtins.print") as print_mock:
            from .interfata import print_menu
            print_menu()
        self.assertEqual(print_mock.call_count,1)
        self.assertIn("comandă invalidă",self.run_command("99"))

    def test_books_commands(self):
        self.assertIn("Total cărți: 2",self.run_command("2"))
        self.assertIn("adăugată",self.run_command("1",["3","Alta","Descriere","Autor"]))
        self.assertEqual(len(self.console._controller.get_books()),3)
        self.assertIn("modificată",self.run_command("3",["3","Titlu nou","","Autor nou"]))
        self.assertEqual(self.console._controller.get_book(3).get_title(),"Titlu nou")
        self.assertEqual(self.console._controller.get_book(3).get_description(),"Descriere")
        self.assertIn("Titlu nou",self.run_command("5",["titlu nou"]))
        self.assertIn("Nu s-a găsit",self.run_command("5",["xyz"]))
        self.assertIn("ștearsă",self.run_command("4",["3"]))
        self.assertEqual(len(self.console._controller.get_books()),2)

    def test_clients_commands(self):
        self.assertIn("Total clienți: 2",self.run_command("7"))
        self.assertIn("adăugat",self.run_command("6",["3","Zamfir Ana",CNP3]))
        self.assertIn("modificat",self.run_command("8",["3","Zamfir Anca",""]))
        self.assertEqual(self.console._controller.get_client(3).get_name(),"Zamfir Anca")
        self.assertIn("Zamfir Anca",self.run_command("10",["anca"]))
        self.assertIn("Nu s-a găsit",self.run_command("10",["xyz"]))
        self.assertIn("șters",self.run_command("9",["3"]))
        self.assertEqual(len(self.console._controller.get_clients()),2)

    def test_rental_commands(self):
        self.assertIn("Nu există cărți închiriate",self.run_command("13"))
        self.assertIn("închiriată",self.run_command("11",["1","2"]))
        self.assertIn("Total cărți închiriate: 1",self.run_command("13"))
        self.assertIn("returnată",self.run_command("12",["2"]))

    def test_report_commands(self):
        self.console=Console(make_report_controller())
        self.assertIn("Ion",self.run_command("15"))
        self.assertIn("Ionescu Maria",self.run_command("16"))
        self.assertIn("Popescu Ion",self.run_command("17"))
        self.assertIn("Popescu Ion",self.run_command("18"))
        self.assertIn("Alta",self.run_command("19"))

    def test_run_loop(self):
        with patch("builtins.input",side_effect=["2","4","abc","0"]),patch("builtins.print") as print_mock:
            self.console.run()
        output="\n".join(str(call.args[0]) for call in print_mock.call_args_list if call.args)
        self.assertIn("Eroare: 'abc' nu este un număr întreg",output)
        with patch("builtins.input",side_effect=EOFError),patch("builtins.print"):
            self.console.run()

class TestBlackBoxRentBook(unittest.TestCase):

    def setUp(self):
        self.controller=make_filled_controller()

    def test_typical_values(self):
        rental=self.controller.rent_book(1,2)
        self.assertEqual(rental.get_client_id(),1)
        self.assertEqual(rental.get_book_id(),2)
        self.assertEqual(len(self.controller.get_active_rentals()),1)

    def test_two_different_books(self):
        self.controller.rent_book(1,1)
        self.controller.rent_book(1,2)
        self.assertEqual(len(self.controller.get_active_rentals()),2)

    def test_boundary_ids(self):
        self.controller.add_book(3,"Alta","Descriere","Autor")
        self.controller.rent_book(1,1)
        self.controller.rent_book(2,3)
        self.assertRaises(ValidationError,self.controller.rent_book,0,2)
        self.assertRaises(ValidationError,self.controller.rent_book,1,0)
        self.assertRaises(RepositoryError,self.controller.rent_book,3,2)
        self.assertRaises(RepositoryError,self.controller.rent_book,1,4)

    def test_invalid_ids(self):
        self.assertRaises(ValidationError,self.controller.rent_book,-1,1)
        self.assertRaises(ValidationError,self.controller.rent_book,1,-1)
        self.assertRaises(ValidationError,self.controller.rent_book,"1",1)
        self.assertRaises(ValidationError,self.controller.rent_book,1,2.5)
        self.assertRaises(ValidationError,self.controller.rent_book,None,1)
        self.assertEqual(self.controller.get_active_rentals(),[])

    def test_nonexistent_client_or_book(self):
        self.assertRaises(RepositoryError,self.controller.rent_book,99,1)
        self.assertRaises(RepositoryError,self.controller.rent_book,1,99)
        self.assertEqual(self.controller.get_active_rentals(),[])

    def test_book_already_rented(self):
        self.controller.rent_book(1,1)
        self.assertRaises(ControllerError,self.controller.rent_book,2,1)
        self.assertRaises(ControllerError,self.controller.rent_book,1,1)
        self.assertEqual(len(self.controller.get_active_rentals()),1)

    def test_rent_again_after_return(self):
        self.controller.rent_book(1,1)
        self.controller.return_book(1)
        self.controller.rent_book(2,1)
        self.assertEqual(self.controller.get_active_rentals()[0].get_client_id(),2)

if __name__=="__main__":
    unittest.main()