#!/usr/bin/env python
# This file is part of Archivematica.
#
# Copyright 2010-2013 Artefactual Systems Inc. <http://artefactual.com>
#
# Archivematica is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# Archivematica is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Archivematica.  If not, see <http://www.gnu.org/licenses/>.
import argparse
import multiprocessing
import os
import shutil

import django

django.setup()

from bagit import make_bag
from django.conf import settings as mcpclient_settings

from archivematica.archivematicaCommon.archivematicaFunctions import get_setting


def get_sip_directories(job, sip_dir):
    """Get a list of directories in the SIP, to be created after bagged."""
    directory_list = []
    for directory, subdirs, _ in os.walk(sip_dir):
        for subdir in subdirs:
            path = os.path.join(directory, subdir).replace(sip_dir + "/", "", 1)
            directory_list.append(path)
    job.pyprint("directory list:")
    for sip_dir in directory_list:
        job.pyprint("\t", sip_dir)
    return directory_list


def create_directories(base_dir, dir_list):
    """Create all the SIP's directories in the bag's data/ folder.

    Some directories should have been created in the data/ folder by the bagit
    command, but create any empty (or unspecified) directories."""
    for directory in dir_list:
        directory = os.path.join(base_dir, directory)
        try:
            os.makedirs(directory)
        except OSError:
            pass


_PAYLOAD_ENTRIES = ("logs/", "objects/", "README.html", "thumbnails/", "metadata/")


def bag_with_empty_directories(job, destination, sip_directory, sip_uuid, algorithm):
    """Create eARK CSIP Information Package structure."""
    os.mkdir(destination)

    # CSIPSTR4: METS.xml at the root
    mets_filename = "METS.%s.xml" % sip_uuid
    mets_source = os.path.join(sip_directory, mets_filename)
    if os.path.exists(mets_source):
        # Rename to METS.xml at root
        shutil.copy(mets_source, os.path.join(destination, "METS.xml"))

    # CSIPSTR9: representations folder
    reps_dir = os.path.join(destination, "representations")
    os.mkdir(reps_dir)
    
    # CSIPSTR10 & CSIPSTR11: representation rep1 and its data folder
    rep1_dir = os.path.join(reps_dir, "rep1")
    os.mkdir(rep1_dir)
    rep1_data_dir = os.path.join(rep1_dir, "data")
    os.mkdir(rep1_data_dir)

    # Move objects to representations/rep1/data/
    objects_source = os.path.join(sip_directory, "objects")
    if os.path.exists(objects_source) and os.path.isdir(objects_source):
        for item in os.listdir(objects_source):
            s = os.path.join(objects_source, item)
            d = os.path.join(rep1_data_dir, item)
            if os.path.isdir(s):
                shutil.copytree(s, d)
            else:
                shutil.copy2(s, d)

    # Also move thumbnails into representations/rep1/data/thumbnails
    thumbnails_source = os.path.join(sip_directory, "thumbnails")
    if os.path.exists(thumbnails_source) and os.path.isdir(thumbnails_source):
        thumbnails_dest = os.path.join(rep1_data_dir, "thumbnails")
        shutil.copytree(thumbnails_source, thumbnails_dest)

    # CSIPSTR5: metadata folder
    metadata_dir = os.path.join(destination, "metadata")
    os.mkdir(metadata_dir)

    # CSIPSTR14, CSIPSTR15: schemas and documentation folders at the root
    schemas_dir = os.path.join(destination, "schemas")
    os.mkdir(schemas_dir)
    documentation_dir = os.path.join(destination, "documentation")
    os.mkdir(documentation_dir)

    # CSIPSTR6: preservation metadata (using currently metadata/ and logs/)
    preservation_dir = os.path.join(metadata_dir, "preservation")
    os.mkdir(preservation_dir)
    
    am_metadata_source = os.path.join(sip_directory, "metadata")
    if os.path.exists(am_metadata_source) and os.path.isdir(am_metadata_source):
        # Copy the contents of the Archivematica metadata folder into preservation
        for item in os.listdir(am_metadata_source):
            s = os.path.join(am_metadata_source, item)
            d = os.path.join(preservation_dir, item)
            if os.path.isdir(s):
                shutil.copytree(s, d)
            else:
                shutil.copy2(s, d)

    logs_source = os.path.join(sip_directory, "logs")
    if os.path.exists(logs_source) and os.path.isdir(logs_source):
        logs_dest = os.path.join(preservation_dir, "logs")
        shutil.copytree(logs_source, logs_dest)

    # Copy README if exists
    readme_source = os.path.join(sip_directory, "README.html")
    if os.path.exists(readme_source):
        shutil.copy2(readme_source, destination)


def call(jobs):
    # Parse arguments
    parser = argparse.ArgumentParser(description="Convert folder into a bag.")
    parser.add_argument("destination")
    parser.add_argument("sip_directory")
    parser.add_argument("sip_uuid")

    algorithm = get_setting(
        "checksum_type", mcpclient_settings.DEFAULT_CHECKSUM_ALGORITHM
    )

    for job in jobs:
        with job.JobContext():
            args = parser.parse_args(job.args[1:])
            bag_with_empty_directories(
                job, args.destination, args.sip_directory, args.sip_uuid, algorithm
            )
