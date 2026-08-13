#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Export /Odometry topic from a ROS bag to TUM trajectory format.

Usage:
    # 1. Record odometry while running front-end
    rosbag record -O frontend_odom /Odometry

    # 2. Export to TUM
    python3 export_odometry_to_tum.py frontend_odom.bag --topic /Odometry \
        -o frontend_odom.tum

Output TUM format:
    timestamp tx ty tz qx qy qz qw
"""

import argparse
import os
import sys

import rosbag


def export_odometry(bag_path, topic, output_path, start_time=None, end_time=None):
    count = 0
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    with rosbag.Bag(bag_path, "r") as bag, open(output_path, "w") as out:
        for _, msg, t in bag.read_messages(topics=[topic]):
            stamp = msg.header.stamp.to_sec()
            if start_time is not None and stamp < start_time:
                continue
            if end_time is not None and stamp > end_time:
                continue

            pos = msg.pose.pose.position
            ori = msg.pose.pose.orientation
            out.write(
                "{:.9f} {:.9f} {:.9f} {:.9f} {:.9f} {:.9f} {:.9f} {:.9f}\n".format(
                    stamp, pos.x, pos.y, pos.z, ori.x, ori.y, ori.z, ori.w
                )
            )
            count += 1

    return count


def list_topics(bag_path):
    with rosbag.Bag(bag_path, "r") as bag:
        info = bag.get_type_and_topic_info()
        for topic, topic_info in sorted(info.topics.items()):
            print("{}  [{}]  messages={}".format(
                topic, topic_info.msg_type, topic_info.message_count))


def main():
    parser = argparse.ArgumentParser(
        description="Export /Odometry from a rosbag to TUM trajectory format"
    )
    parser.add_argument("bag", help="Input rosbag path")
    parser.add_argument(
        "--topic", default="/Odometry",
        help="Odometry topic to export (default: /Odometry)")
    parser.add_argument(
        "-o", "--output", default=None,
        help="Output .tum file path; default is <bag>_Odometry.tum")
    parser.add_argument("--start-time", type=float, default=None)
    parser.add_argument("--end-time", type=float, default=None)
    parser.add_argument(
        "--list-topics", action="store_true",
        help="List topics and message types in the bag, then exit")
    args = parser.parse_args()

    if not os.path.isfile(args.bag):
        print("Bag not found: {}".format(args.bag), file=sys.stderr)
        sys.exit(1)

    if args.list_topics:
        list_topics(args.bag)
        return

    output_path = args.output
    if not output_path:
        base = os.path.splitext(os.path.basename(args.bag))[0]
        output_path = os.path.abspath("{}_Odometry.tum".format(base))

    count = export_odometry(
        args.bag, args.topic, output_path,
        start_time=args.start_time, end_time=args.end_time)

    if count == 0:
        print("No odometry messages exported from {}".format(args.topic),
              file=sys.stderr)
        sys.exit(2)

    print("Exported {} odometry poses to {}".format(count, output_path))


if __name__ == "__main__":
    main()
