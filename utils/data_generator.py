from faker import Faker

fake = Faker()


def random_string(length=8):
    return fake.lexify(text="?" * length)


def random_email(domain="nsplus.com"):
    username = fake.user_name()
    return f"{username[:10]}@{domain}"


def random_phone(length=10):
    return fake.msisdn()[:length]


def random_name():
    return fake.first_name() + " " + fake.last_name()


def random_date_of_birth():
    return fake.date_of_birth(minimum_age=18, maximum_age=60).strftime("%Y-%m-%d")
