import pytest

import server

EMAIL = 'john@simplylift.co'
BOOK_URL = '/book/Spring%20Festival/Simply%20Lift'
LOGIN_TITLE = b'Welcome to the GUDLFT Registration Portal'


@pytest.fixture
def journey_data(monkeypatch):
    clubs = [
        {'name': 'Simply Lift', 'email': EMAIL, 'points': '13'},
        {
            'name': 'Iron Temple',
            'email': 'admin@irontemple.com',
            'points': '4',
        },
        {
            'name': 'She Lifts',
            'email': 'kate@shelifts.co.uk',
            'points': '12',
        },
    ]
    competitions = [
        {
            'name': 'Spring Festival',
            'date': '2099-03-27 10:00:00',
            'numberOfPlaces': '25',
        },
        {
            'name': 'Fall Classic',
            'date': '2099-10-22 13:30:00',
            'numberOfPlaces': '13',
        },
    ]
    monkeypatch.setattr(server, 'clubs', clubs)
    monkeypatch.setattr(server, 'competitions', competitions)
    return clubs, competitions


def login(client, email=EMAIL):
    return client.post(
        '/showSummary', data={'email': email}, follow_redirects=True
    )


def buy(client, places):
    return client.post(
        '/purchasePlaces',
        data={
            'competition': 'Spring Festival',
            'club': 'Simply Lift',
            'places': places,
        },
        follow_redirects=True,
    )


def test_secretary_books_places_from_login_to_points_board(
        client, journey_data):
    clubs, competitions = journey_data
    assert LOGIN_TITLE in client.get('/').data
    summary = login(client)
    assert b'Welcome, Simply Lift' in summary.data
    assert b'Spring Festival' in summary.data
    assert b'Places available: 25' in client.get(BOOK_URL).data
    result = buy(client, '2')
    assert b'Great-booking complete!' in result.data
    assert int(clubs[0]['points']) == 11
    assert int(competitions[0]['numberOfPlaces']) == 23
    board = client.get('/pointsDisplay')
    assert b'Simply Lift' in board.data
    assert b'<td class="number">11</td>' in board.data


def test_booking_rules_hold_across_several_purchases(client, journey_data):
    clubs, competitions = journey_data
    login(client)
    assert b'more than 12' in buy(client, '13').data
    assert b'Great-booking complete!' in buy(client, '12').data
    assert b'more than 12' in buy(client, '1').data
    assert int(clubs[0]['points']) == 1
    assert int(competitions[0]['numberOfPlaces']) == 13


def test_wrong_email_then_correct_email(client, journey_data):
    wrong = login(client, 'wrong@example.com')
    assert b'Sorry, that email was not found.' in wrong.data
    assert LOGIN_TITLE in wrong.data
    assert b'Welcome, Simply Lift' in login(client).data


def test_logout_returns_to_login_page(client, journey_data):
    login(client)
    page = client.get('/logout', follow_redirects=True)
    assert LOGIN_TITLE in page.data
    assert b'Welcome, Simply Lift' not in page.data


def test_points_board_is_visible_without_login(client, journey_data):
    board = client.get('/pointsDisplay')
    assert board.status_code == 200
    for name in (b'Simply Lift', b'Iron Temple', b'She Lifts'):
        assert name in board.data
    assert b'john@simplylift.co' not in board.data
