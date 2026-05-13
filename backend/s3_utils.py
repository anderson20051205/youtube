import os
import boto3

s3 = boto3.client(
    's3',
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY"),
    aws_secret_access_key=os.getenv("AWS_SECRET_KEY"),
    region_name=os.getenv("AWS_REGION", "us-east-1")
)

BUCKET = os.getenv("S3_BUCKET", "andertube-videos")

def subir_archivo(archivo_local, nombre_s3, tipo):
    try:
        s3.upload_file(archivo_local, BUCKET, nombre_s3, 
                      ExtraArgs={'ContentType': tipo})
        return f"https://{BUCKET}.s3.amazonaws.com/{nombre_s3}"
    except Exception as e:
        print(f"Error: {e}")
        return None

def eliminar_archivo(nombre_s3):
    try:
        s3.delete_object(Bucket=BUCKET, Key=nombre_s3)
        return True
    except:
        return False