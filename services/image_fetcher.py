"""Rendering of Sentinel-2 visualisation evalscripts as PNG images."""

import base64
from io import BytesIO

import matplotlib.pyplot as plt
from sentinelhub import CRS, BBox, DataCollection, MimeType, SentinelHubRequest, bbox_to_dimensions

from analyses.evalscript_utils import get_evalscript
from sentinel_hub_config import get_sentinel_hub_config


class ImageFetcher:
    def fetch_image(self, bbox_coords, start_date, end_date, mode):
        """Render ``mode`` over the bounding box at up to 10 m resolution as a base64 PNG."""
        bbox = BBox(bbox=bbox_coords, crs=CRS.WGS84)
        size = bbox_to_dimensions(bbox, resolution=10)

        # Sentinel Hub caps outputs at 2500 px; a smaller cap keeps responses fast.
        max_size = 870
        if size[0] > max_size or size[1] > max_size:
            aspect_ratio = size[0] / size[1]

            if size[0] > size[1]:
                new_width = max_size
                new_height = int(new_width / aspect_ratio)
            else:
                new_height = max_size
                new_width = int(new_height * aspect_ratio)

            size = (new_width, new_height)

        evalscript = get_evalscript(mode)

        request_sh = SentinelHubRequest(
            evalscript=evalscript,
            input_data=[
                SentinelHubRequest.input_data(
                    data_collection=DataCollection.SENTINEL2_L2A,
                    time_interval=(start_date, end_date),
                )
            ],
            responses=[SentinelHubRequest.output_response("default", MimeType.TIFF)],
            bbox=bbox,
            size=size,
            config=get_sentinel_hub_config(),
        )

        image = request_sh.get_data()[0]
        buffered = BytesIO()
        plt.imsave(buffered, image, format="png")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        return img_str
