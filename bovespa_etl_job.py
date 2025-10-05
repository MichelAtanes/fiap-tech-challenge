import sys
from awsglue.transforms import *
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from awsglue.job import Job
from awsgluedq.transforms import EvaluateDataQuality
from awsglue.dynamicframe import DynamicFrame
import gs_now
from pyspark.sql import functions as SqlFuncs

def sparkAggregate(glueContext, parentFrame, groups, aggs, transformation_ctx) -> DynamicFrame:
    aggsFuncs = []
    for column, func in aggs:
        aggsFuncs.append(getattr(SqlFuncs, func)(column))
    result = parentFrame.toDF().groupBy(*groups).agg(*aggsFuncs) if len(groups) > 0 else parentFrame.toDF().agg(*aggsFuncs)
    return DynamicFrame.fromDF(result, glueContext, transformation_ctx)

args = getResolvedOptions(sys.argv, ['JOB_NAME'])
sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session
job = Job(glueContext)
job.init(args['JOB_NAME'], args)

# Default ruleset used by all target nodes with data quality enabled
DEFAULT_DATA_QUALITY_RULESET = """
    Rules = [
        ColumnCount > 0
    ]
"""

# Script generated for node Amazon S3
AmazonS3_node1753492959242 = glueContext.create_dynamic_frame.from_options(format_options={}, connection_type="s3", format="parquet", connection_options={"paths": ["s3://fiappostecdesafiofinal/IBOVDia_25-07-25.parquet"], "recurse": True}, transformation_ctx="AmazonS3_node1753492959242")

# Script generated for node Add Current Timestamp
AddCurrentTimestamp_node1753493376470 = AmazonS3_node1753492959242.gs_now(colName="Data", dateFormat="%Y-%m-%d")

# Script generated for node Drop Fields
DropFields_node1753495141360 = DropFields.apply(frame=AddCurrentTimestamp_node1753493376470, paths=[], transformation_ctx="DropFields_node1753495141360")

# Script generated for node Aggregate
Aggregate_node1753493051658 = sparkAggregate(glueContext, parentFrame = DropFields_node1753495141360, groups = ["Data", "CodPreg", "Acao", "Tipo", "Qtd Teorica", "Part%"], aggs = [["Data", "max"], ["Qtd Teorica", "sum"], ["Acao", "count"], ["Part%", "avg"]], transformation_ctx = "Aggregate_node1753493051658")

# Script generated for node Rename Field
RenameField_node1753494025287 = RenameField.apply(frame=Aggregate_node1753493051658, old_name="`max(Data)`", new_name="Datault", transformation_ctx="RenameField_node1753494025287")

# Script generated for node Rename Field
RenameField_node1753494080191 = RenameField.apply(frame=RenameField_node1753494025287, old_name="CodPreg", new_name="Código", transformation_ctx="RenameField_node1753494080191")

# Script generated for node Rename Field
RenameField_node1753494083690 = RenameField.apply(frame=RenameField_node1753494080191, old_name="Part%", new_name="`Part(%)`", transformation_ctx="RenameField_node1753494083690")

# Script generated for node Rename Field
RenameField_node1753494086711 = RenameField.apply(frame=RenameField_node1753494083690, old_name="`sum(Qtd Teorica)`", new_name="Somada Quantidade", transformation_ctx="RenameField_node1753494086711")

# Script generated for node Rename Field
RenameField_node1753494089642 = RenameField.apply(frame=RenameField_node1753494086711, old_name="`count(Acao)`", new_name="Numde Ações", transformation_ctx="RenameField_node1753494089642")

# Script generated for node Rename Field
RenameField_node1753495651781 = RenameField.apply(frame=RenameField_node1753494089642, old_name="`avg(Part%)`", new_name="MeddePart%", transformation_ctx="RenameField_node1753495651781")

# Script generated for node Amazon S3
EvaluateDataQuality().process_rows(frame=RenameField_node1753495651781, ruleset=DEFAULT_DATA_QUALITY_RULESET, publishing_options={"dataQualityEvaluationContext": "EvaluateDataQuality_node1753491775268", "enableDataQualityResultsPublishing": True}, additional_options={"dataQualityResultsPublishing.strategy": "BEST_EFFORT", "observations.scope": "ALL"})
AmazonS3_node1753494820554 = glueContext.getSink(path="s3://refinedfiapfinal/refined/", connection_type="s3", updateBehavior="UPDATE_IN_DATABASE", partitionKeys=["Data", "Acao"], enableUpdateCatalog=True, transformation_ctx="AmazonS3_node1753494820554")
AmazonS3_node1753494820554.setCatalogInfo(catalogDatabase="bovespa_db",catalogTableName="bovespa_refined_daily")
AmazonS3_node1753494820554.setFormat("glueparquet", compression="snappy")
AmazonS3_node1753494820554.writeFrame(RenameField_node1753495651781)
job.commit()