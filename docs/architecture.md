# Engine architecture

## Raster processing

Python provides the CLI, typed tile identity and standard-library concurrency. GDAL handles GeoTIFF and WebP codecs, colour interpolation and AWS virtual paths. Subprocess arguments are passed verbatim with per-command timeouts and captured error output. Subprocesses keep native bindings and Python ABI compatibility out of the package. The cost of starting a process per tile is an open benchmark question.

`gdaldem color-relief` maps band 1 through an original palette in metres. Numeric stops interpolate between deep water, lowland and high terrain colours. The `nv` stop is transparent for a source band with a declared NoData value. WebP decodes directly in browsers and supports transparency. Lossless mode preserves the selected display colours. Analytical elevation values stay in the source GeoTIFF.

Every encode renders in a private temporary directory. Local output is replaced only after rendering succeeds. For S3, GDAL 3.11's `gdal vsi copy` publishes the completed file through `/vsis3/`. Render and upload use separate processes so unsigned input can coexist with a signed upload in a different region. S3 source reads use embedded GeoTIFF metadata and suppress sibling files. Cloud write behaviour and upload retries still need integration testing. [GDAL WebP driver](https://gdal.org/en/stable/drivers/raster/webp.html) · [Virtual file systems](https://gdal.org/en/stable/user/virtual_file_systems.html) · [VSI copy](https://gdal.org/en/stable/programs/gdal_vsi_copy.html)

## Tile addressing and bounded work

An XYZ tile is a discrete `z/x/y` index. Zoom `z` has `2**z` columns and rows, with x increasing east and y increasing south from the northwest. Geographic coordinates use longitude and latitude in degrees. Web Mercator (EPSG:3857) uses projected metres and supplies the grid used by common web maps. Stratum reuses the XYZ address as the source and output key so the browser can place encoded tiles without an API request. The initial renderer assumes the input is already aligned to its expected XYZ cell and leaves reprojection, mosaicking and resizing for later.

A lazy iterator enumerates theoretical coordinates. A whole zoom has `4**z` possible tiles. Source coverage and source zoom ranges require separate validation. Batch processing caps both running and queued work and enforces a second cap on total tiles attempted. Threads orchestrate external GDAL processes. Retry policies, cancellation, checkpointing, concurrency benchmarks and coverage discovery remain open.

## Storage and delivery

The bucket name combines project, environment, account and region. The template enables encryption, versioning and retention on deletion and replacement. Versions accumulate until deliberately managed. Recreating a deleted stack under the same name can require importing its retained bucket or choosing another environment name.

CloudFront serves static objects with HTTPS, compression where applicable and the managed CachingOptimized policy. Viewers have public read access through CloudFront. The S3 bucket stays private and its policy accepts read access from the specific distribution via Origin Access Control. CORS is configured for GET and HEAD. See the AWS documentation for [origin access](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html) and [managed cache policies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-cache-policies.html).

A future worker launches with the instance profile named by the stack output and obtains temporary credentials from EC2 instance metadata. The role can upload WebP files under the output prefix and abort failed multipart uploads there. Signed input reads are optional and scoped to TIFF objects under one configured source prefix. Public Terrain Tiles reads use anonymous access. The role has no bucket-wide list or delete permission. Authenticated source buckets in another account also require an allow policy on the source side.

## Repository boundary

The engine runs on a workstation or a future worker without a browser. Stratum Web renders XYZ assets and holds interactive selection state without a Python runtime. Their starting integration point is a read-only tile URL convention. The tentative asynchronous job contract lives in the web repository.
