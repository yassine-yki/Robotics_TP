# Robotics 2 · HESTIM FabLab

[UGOT classroom video (MP4, 37 s)](videos/ugot-classroom.mp4) · [Python files](Python) · [Photos and diagrams](images) · [Hanoi move log](Python/TP3/logs/hanoi.txt)

## TP 1 · UGOT and Yanshee

We assembled the [two-wheeled UGOT](images/ugot/11-assembled-car.png) and used [uBlockly](images/ugot/12-ublockly.png) to drive in a circle. Our final settings were 20 cm/s forward and 40°/s to the left for 30 seconds. The program allowed two seconds for balancing before the run.

[![UGOT at 10.0 seconds](images/ugot/video-stills/10.0s.png)](videos/ugot-classroom.mp4) | [![UGOT at 13.3 seconds](images/ugot/video-stills/13.3s.png)](videos/ugot-classroom.mp4) | [![UGOT at 16.7 seconds](images/ugot/video-stills/16.7s.png)](videos/ugot-classroom.mp4) | [![UGOT at 20.0 seconds](images/ugot/video-stills/20.0s.png)](videos/ugot-classroom.mp4) | [![UGOT at 23.3 seconds](images/ugot/video-stills/23.3s.png)](videos/ugot-classroom.mp4)
:---: | :---: | :---: | :---: | :---:
10.0 s | 13.3 s | 16.7 s | 20.0 s | 23.3 s

The car passed the same floor mark about 13.3 seconds apart. A constant 40°/s would give a 9-second lap. The recording shows the classroom demonstration. The block diagram reconstructs the program from our screenshot and settings.

We counted [17 revolute joints on Yanshee](images/yanshee/14-joints.png). Taking the torso as the reference gives 18 links in the kinematic tree. The [joint close-ups](images/yanshee/joints) follow the robot’s left and right.

## TP 2 · Python motion control

The [UGOT program](Python/TP2/tp2_ugot.py) drives forward, pauses, turns and runs a three-turn Sway sequence. Yanshee raised both arms and danced in the lab. The [reconstructed program](Python/TP2/tp2_yanshee.py) uses a new arm sequence. Only UGOT was demonstrated to the class.

Run the previews from the repository root with Python 3. They require no hardware or robot SDK.

```sh
python Python/TP2/tp2_ugot.py
python Python/TP2/tp2_yanshee.py --task dance
python Python/TP2/tp2_yanshee.py --task routine
python Python/TP2/tp2_yanshee.py --task elbows
```

The [saved previews](Python/TP2/previews) list the commands. The two `*_check.py` scripts query the robot’s status separately.

## Bonus TP 3 · Dobot Magician E6

[![Dobot Magician E6 with its six joints and close-ups](images/dobot/23-e6-joint-details.png)](images/dobot)

[Joint ranges and close-ups](images/dobot) · [Seven simulated moves](images/dobot/24-hanoi-moves.png) · [Simulation log](Python/TP3/logs/hanoi.txt)

We completed the five programming tasks in the [Tower of Hanoi solution](Python/TP3/tp3.py). The [starter](Python/TP3/tp3_starter.py) and [simulator](Python/TP3/cobot.py) came with the exercise. We used the simulator’s default positions for A, B and C. We did not teach points on the physical arm or demonstrate this task live.

```sh
python Python/TP3/hello.py
python Python/TP3/check_limits.py
python Python/TP3/tp3.py --round-trip
python Python/TP3/tp3.py
```

The [simulation logs](Python/TP3/logs) show the two expected safety refusals, the round trip and the seven moves that left cubes 3, 2 and 1 on C from bottom to top.

## Offline checks

Run these checks one at a time. The Yanshee and Dobot tests use Python’s standard library. The UGOT tests also require `ugot==0.2.13` and `grpcio`.

```sh
python Python/TP2/test_yanshee_offline.py
python Python/TP2/test_yanshee_status.py
python Python/TP2/test_ugot_offline.py
python Python/TP2/test_ugot_status.py
python Python/TP3/test_tp3.py -v
```

**Lab safety.** The examples above run offline. Before any hardware trial, review the program with the instructor, clear the motion area and keep a local stop within reach.
