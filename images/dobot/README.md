# Dobot Magician E6

[![The six joints of the Dobot Magician E6](23-e6-joints.png)](23-e6-joint-details.png)

## Joint close-ups

The fixed base and six moving links form an open chain. Each joint adds one rotational degree of freedom. The ranges below come from the TP 3 handout, page 2.

J1 · Base rotation | J2 · Shoulder | J3 · Elbow
:---: | :---: | :---:
[![J1 at the base](joints/j1.png)](joints/j1.png) | [![J2 at the shoulder](joints/j2.png)](joints/j2.png) | [![J3 at the elbow](joints/j3.png)](joints/j3.png)
±360° | ±135° | ±154°

J4 · Wrist bend | J5 · Wrist swivel | J6 · Tool rotation
:---: | :---: | :---:
[![J4 at the first wrist joint](joints/j4.png)](joints/j4.png) | [![J5 at the second wrist joint](joints/j5.png)](joints/j5.png) | [![J6 at the tool flange](joints/j6.png)](joints/j6.png)
±160° | ±173° | ±360°

[Full diagram with close-ups](23-e6-joint-details.png) · [Dobot’s 3D model](https://github.com/Dobot-Arm/DOBOT_6Axis_ROS2_V4/tree/7807ef8fb31e8f86a76cd474a4a9cddffef6eca9/dobot_rviz) · [MIT licence, © 2026 Dobot](Dobot-LICENSE.txt)

## Tower of Hanoi

Read each row from left to right. Each panel shows the state of the three stacks after a cube is released. The numbers identify the cubes. Cube 3 moves to C in the fourth move and stays there.

[![The starting stack on A and all seven simulated moves to C](24-hanoi-moves.png)](24-hanoi-moves.svg)

[Python solution](../../Python/TP3/tp3.py) · [Seven simulated moves](../../Python/TP3/logs/hanoi.txt) · [Vector diagram](24-hanoi-moves.svg)
