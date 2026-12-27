from aiogram.fsm.state import State, StatesGroup


class RegistrationState(StatesGroup):
    gender = State()
    looking_for = State()
    name = State()
    age = State()
    city = State()
    bio = State()
    media = State()


class EditProfileState(StatesGroup):
    name = State()
    age = State()
    city = State()
    bio = State()
    media = State()
    looking_for = State()


class FeedState(StatesGroup):
    browsing = State()
    waiting_like_message = State()
