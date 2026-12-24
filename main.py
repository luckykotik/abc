from kivy.config import Config
Config.set("graphics", "width", "1100")
Config.set("graphics", "height", "720")
Config.set("graphics", "minimum_width", "760")
Config.set("graphics", "minimum_height", "560")

from kivy.app import App
from app.core.database import Database
from app.infrastructure.seed import seed_database
from app.presentation.root import EduAppRoot


class EducationApp(App):
    title = "Учебный центр"

    def build(self):
        self.database = Database()
        self.database.create_tables()
        seed_database(self.database.session_factory)
        return EduAppRoot(self.database.session_factory)

    def on_stop(self):
        self.database.close()


if __name__ == "__main__":
    EducationApp().run()
