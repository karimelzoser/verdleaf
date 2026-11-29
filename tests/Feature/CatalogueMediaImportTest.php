<?php
namespace Tests\Feature;
use Tests\TestCase;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Storage;
use App\Models\{Product,Variant,MediaAsset};
class CatalogueMediaImportTest extends TestCase{
 use RefreshDatabase;
 public function test_dry_run_apply_idempotency_and_no_overwrite():void{
  Storage::fake('local');
  $p=Product::create(['slug'=>'qa-herb','name'=>'QA herb','category'=>'Herbs','status'=>'draft']);
  $v=$p->variants()->create(['sku'=>'QA-1','form'=>'Cut','status'=>'draft']);
  $dir=sys_get_temp_dir().'/vl-media-'.bin2hex(random_bytes(8));mkdir($dir);mkdir($dir.'/images');
  // A tiny valid WebP file, used only as an isolated test fixture.
  $bytes=base64_decode('UklGRiIAAABXRUJQVlA4IBYAAAAwAQCdASoBAAEADsD+JaQAA3AAAAAA');
  $hash=hash('sha256',$bytes);file_put_contents($dir.'/images/'.$hash.'.webp',$bytes);
  $row=['slug'=>'qa-herb','form'=>'Cut','file'=>'images/'.$hash.'.webp','sha256'=>$hash,'alt'=>'Synthetic test fixture','credit'=>'Test fixture','source_url'=>'https://example.test/photo','license_url'=>'https://example.test/license'];
  file_put_contents($dir.'/catalogue-media.json',json_encode(['version'=>1,'images'=>[$row]]));
  try{
   $this->artisan('verdleaf:import-catalogue-media',['directory'=>$dir])->assertExitCode(0);$this->assertNull($v->fresh()->media_asset_id);
   $this->artisan('verdleaf:import-catalogue-media',['directory'=>$dir,'--apply'=>true])->assertExitCode(0);$v->refresh();$id=$v->media_asset_id;$this->assertNotNull($id);$this->assertSame('draft',$v->status);
   Storage::disk('local')->assertExists('catalogue-import/'.$hash.'.webp');
   $this->artisan('verdleaf:import-catalogue-media',['directory'=>$dir,'--apply'=>true])->assertExitCode(0);$this->assertSame($id,$v->fresh()->media_asset_id);$this->assertSame(1,MediaAsset::count());
   file_put_contents($dir.'/images/'.$hash.'.webp','invalid');$this->artisan('verdleaf:import-catalogue-media',['directory'=>$dir,'--apply'=>true])->assertExitCode(1);
  }finally{unlink($dir.'/images/'.$hash.'.webp');unlink($dir.'/catalogue-media.json');rmdir($dir.'/images');rmdir($dir);}
 }
}
