<?php
namespace Tests\Feature;
use Tests\TestCase;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Database\Seeders\PreviewCatalogueSeeder;
use App\Models\{Product,Variant};
class PreviewCatalogueSeederTest extends TestCase{
 use RefreshDatabase;
 public function test_reference_import_is_idempotent_and_draft_only():void{
  $this->seed(PreviewCatalogueSeeder::class);
  $this->assertSame(44,Product::count());
  $this->assertSame(44,Product::where('status','draft')->count());
  $data=json_decode(file_get_contents(database_path('data/preview-catalogue.json')),true,512,JSON_THROW_ON_ERROR);
  $expected=array_sum(array_map(fn($p)=>count($p['forms']),$data['products']));
  $this->assertSame($expected,Variant::count());
  $this->assertSame($expected,Variant::where('status','draft')->count());
  $this->assertSame($expected,Variant::whereNotNull('form_ar')->whereNotNull('description_ar')->whereNotNull('specifications_ar')->count());
  $variant=Variant::firstOrFail();$variant->update(['description_ar'=>'محتوى مخصص']);
  $p=Product::where('slug','chamomile')->firstOrFail();
  $p->update(['status'=>'published','name'=>'Approved custom title','reviewed_at'=>now()]);
  $this->seed(PreviewCatalogueSeeder::class);
  $this->assertSame(44,Product::count());
  $this->assertSame($expected,Variant::count());
  $this->assertSame('Approved custom title',$p->fresh()->name);
  $this->assertSame('published',$p->fresh()->status);
  $this->assertSame('محتوى مخصص',$variant->fresh()->description_ar);
 }
}