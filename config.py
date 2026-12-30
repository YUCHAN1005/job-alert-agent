"""설정: 이 파일만 고치면 검색어·매칭 기준을 바꿀 수 있어요."""

GITHUB_USER = "YUCHAN1005"

# Notion 데이터베이스 "채용공고 알림 (사람인 · GitHub 매칭)"의 데이터 소스 ID
NOTION_DATA_SOURCE_ID = "446220c3-d03e-8120-81a6-000b739a8a35"

# 최근 며칠 안에 올라온 공고만 수집 (하루 2번 돌기 때문에 여유 있게 3일)
PUBLISHED_WITHIN_DAYS = 3

# 이 점수 미만인 공고는 Notion에 올리지 않음 (0~100)
MIN_SCORE = 25

# 경력 조건: 신입(1), 신입/경력(3). 인턴 고용형태(4, 11)는 경력 조건과 상관없이 포함.
# 경력무관(0)까지 받고 싶으면 0을 추가하세요.
EXPERIENCE_CODES = {"1", "3"}
INTERN_JOB_TYPES = {"4", "11"}

# 스킬 사전
#   profile : GitHub 레포(설명·README·토픽)에서 찾을 단어 (소문자로 비교)
#   langs   : GitHub 레포 주 언어가 이 값이면 해당 스킬로 셈
#   posting : 공고(제목·키워드·직무명)에서 찾을 단어
#   search  : 사람인 검색어 (None이면 검색에는 쓰지 않고 점수에만 반영)
#   core    : True인 스킬이 하나 이상 맞아야 공고를 올림 (Python만 맞는 공고 같은 잡음 제거)
SKILLS = {
    "ROS": {
        "profile": ["ros 2", "ros2", "rclpy", "colcon", "rosbag", "ros "],
        "posting": ["ROS", "ROS2", "ROS 2"],
        "search": "ROS",
        "core": True,
    },
    "로봇": {
        "profile": ["robot", "로봇", "turtlebot"],
        "posting": ["로봇", "로보틱스", "Robot", "Robotics"],
        "search": "로봇 소프트웨어",
        "core": True,
    },
    "협동로봇": {
        "profile": ["doosan", "m0609", "cobot", "협동로봇", "manipulator", "pick & place", "pick and place", "rg2"],
        "posting": ["협동로봇", "매니퓰레이터", "로봇팔", "Manipulator", "코봇", "Cobot", "두산로보틱스"],
        "search": "협동로봇",
        "core": True,
    },
    "자율주행·SLAM": {
        "profile": ["nav2", "slam", "navigation", "lane", "lidar", "자율주행", "순찰"],
        "posting": ["자율주행", "SLAM", "AMR", "AGV", "Nav2", "Navigation", "모바일로봇", "이동로봇"],
        "search": "자율주행",
        "core": True,
    },
    "머신비전": {
        "profile": ["opencv", "yolo", "vision", "비전", "검사", "inspection"],
        "posting": ["머신비전", "비전", "Vision", "OpenCV", "영상처리", "검사장비", "외관검사"],
        "search": "머신비전",
        "core": True,
    },
    "AI·딥러닝": {
        "profile": ["yolo", "pytorch", "whisper", "gpt", "deep learning", "딥러닝", "llm", "openrouter"],
        "posting": ["딥러닝", "인공지능", "PyTorch", "YOLO", "LLM", "AI엔지니어", "AI 엔지니어", "Physical AI", "피지컬AI"],
        "search": "피지컬 AI",
        "core": True,
    },
    "임베디드": {
        "profile": ["arduino", "pico", "esp32", "firmware", "stm32", "embedded", "펌웨어", "센서", "peltier"],
        "posting": ["임베디드", "펌웨어", "Embedded", "Firmware", "MCU", "STM32", "아두이노", "Arduino"],
        "search": "임베디드 소프트웨어",
        "core": True,
    },
    "로봇 시뮬레이션": {
        "profile": ["isaac sim", "isaac", "gazebo", "urdf", "rviz", "simulation", "시뮬레이션"],
        "posting": ["Isaac", "Gazebo", "시뮬레이션", "디지털트윈", "디지털 트윈", "Digital Twin", "URDF"],
        "search": "로봇 시뮬레이션",
        "core": True,
    },
    "스마트팩토리": {
        "profile": ["pcb", "inspection cell", "factory", "공정", "포설", "자동화"],
        "posting": ["스마트팩토리", "공장자동화", "자동화설비", "FA엔지니어", "MES", "PLC"],
        "search": "스마트팩토리",
        "core": True,
    },
    "Python": {
        "profile": ["python"],
        "langs": ["Python", "Jupyter Notebook"],
        "posting": ["Python", "파이썬"],
        "search": None,
        "core": False,
    },
    "C++": {
        "profile": ["c++"],
        "langs": ["C++", "C"],
        "posting": ["C++", "C/C++"],
        "search": None,
        "core": False,
    },
    "웹 백엔드": {
        "profile": ["fastapi", "flask", "django", "sqlite", "websocket"],
        "posting": ["FastAPI", "Flask", "Django", "백엔드", "Backend"],
        "search": None,
        "core": False,
    },
}
