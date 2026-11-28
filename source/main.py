import game_framework
import settings
from title_mode import TitleMode


def main():
    game_framework.run(TitleMode(), setup=settings.apply_saved)  # 저장된 설정 적용 후 메인 화면부터


if __name__ == "__main__":
    main()
