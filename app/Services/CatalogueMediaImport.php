<?php
namespace App\Services;
use App\Models\{Product,Variant,MediaAsset};
use Illuminate\Support\Facades\{DB,Storage};
use RuntimeException;
class CatalogueMediaImport {
 public function run(string $directory,bool $apply=false):array{
  $base=realpath($directory);
  if(!$base||!is_dir($base))throw new RuntimeException('Bundle directory not found.');
  $manifest=json_decode(file_get_contents($base.'/catalogue-media.json'),true,512,JSON_THROW_ON_ERROR);
  if(($manifest['version']??0)!==1||!is_array($manifest['images']??null)||count($manifest['images'])>200)throw new RuntimeException('Invalid bundle manifest.');
  $rows=[];$seen=[];$stats=['verified'=>0,'attached'=>0,'skipped'=>0,'missing_records'=>0];
  foreach($manifest['images'] as $row){
   foreach(['slug','form','file','sha256','alt','credit','source_url','license_url'] as $key)if(!array_key_exists($key,$row))throw new RuntimeException('Missing manifest field: '.$key);
   if(!preg_match('/^[a-z0-9-]+$/D',$row['slug'])||!preg_match('/^[a-f0-9]{64}$/D',$row['sha256'])||$row['file']!=='images/'.$row['sha256'].'.webp'||!is_string($row['alt'])||mb_strlen($row['alt'])>255||!is_string($row['credit'])||!trim($row['credit'])||mb_strlen($row['credit'])>255)throw new RuntimeException('Invalid media metadata.');
   foreach(['source_url','license_url'] as $key)if(!filter_var($row[$key],FILTER_VALIDATE_URL)||parse_url($row[$key],PHP_URL_SCHEME)!=='https')throw new RuntimeException('HTTPS source and license required.');
   $key=$row['slug'].'|'.$row['form'];if(isset($seen[$key]))throw new RuntimeException('Duplicate catalogue target.');$seen[$key]=true;
   $file=realpath($base.'/'.$row['file']);
   if(!$file||!str_starts_with($file,$base.DIRECTORY_SEPARATOR)||!is_file($file)||filesize($file)>5242880||hash_file('sha256',$file)!==$row['sha256'])throw new RuntimeException('Invalid media file: '.$row['file']);
   $info=@getimagesize($file);if(!$info||$info['mime']!=='image/webp'||max($info[0],$info[1])>6000)throw new RuntimeException('Unsupported image content.');
   $p=Product::where('slug',$row['slug'])->first();
   $target=$row['form']===null?$p:$p?->variants()->where('form',$row['form'])->first();
   $stats['verified']++;
   if(!$target){$stats['missing_records']++;continue;}
   if($target->status!=='draft'||$target->media_asset_id){$stats['skipped']++;continue;}
   $rows[]=[$target,$row,$file];
  }
  if(!$apply)return $stats+['eligible'=>count($rows)];
  foreach($rows as [$target,$row,$file]){
   $path='catalogue-import/'.$row['sha256'].'.webp';
   DB::transaction(function()use($target,$row,$file,$path,&$stats){
    $current=$target->newQuery()->lockForUpdate()->findOrFail($target->id);
    if($current->status!=='draft'||$current->media_asset_id){$stats['skipped']++;return;}
    $asset=MediaAsset::where('path',$path)->first();
    if($asset&&$asset->status!=='published'){$stats['skipped']++;return;}
    if(!$asset){
     $stream=fopen($file,'rb');try{if(!Storage::disk('local')->put($path,$stream))throw new RuntimeException('Unable to store media.');}finally{fclose($stream);}
     $asset=MediaAsset::create(['path'=>$path,'mime'=>'image/webp','alt'=>$row['alt'],'credit'=>$row['credit'],'source_url'=>$row['source_url'],'license_url'=>$row['license_url'],'status'=>'published']);
    }
    $current->update(['media_asset_id'=>$asset->id]);$stats['attached']++;
   });
  }
  return $stats+['eligible'=>count($rows)];
 }
}
