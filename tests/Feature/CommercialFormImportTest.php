<?php
namespace Tests\Feature;
use Tests\TestCase;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Http\UploadedFile;
use App\Models\{User,Product,Variant};
class CommercialFormImportTest extends TestCase{
 use RefreshDatabase;
 public function test_import_preserves_blank_fields_and_draft_status():void{
  $this->actingAs(User::create(['name'=>'QA admin','email'=>'qa-form-import@example.test','password'=>'synthetic-long-password','role'=>'admin']));
  $p=Product::create(['slug'=>'qa-import','name'=>'QA herb','category'=>'Herbs','status'=>'draft']);
  $v=$p->variants()->create(['sku'=>'QA-CUT','form'=>'Cut','grade'=>'Original','status'=>'draft','description'=>'Preserve']);
  $csv="sku,form_ar,grade,description,description_ar,specifications,specifications_ar,packaging,packaging_ar\nQA-CUT,مقطع,Test grade,,وصف اختبار,Test specification,مواصفة اختبار,Test packing,تعبئة اختبار\n";
  $this->get('/admin/forms/import')->assertOk();
  $this->get('/admin/forms/export')->assertOk();
  $this->post('/admin/forms/preview',['file'=>UploadedFile::fake()->createWithContent('forms.csv',$csv)])->assertRedirect()->assertSessionHasNoErrors();
  $this->assertSame('Original',$v->fresh()->grade);
  $this->post('/admin/forms/commit',['confirmed'=>1])->assertRedirect()->assertSessionHasNoErrors();
  $v->refresh();$this->assertSame('Test grade',$v->grade);$this->assertSame('Preserve',$v->description);$this->assertSame(['مواصفة اختبار'],$v->specifications_ar);$this->assertSame('draft',$v->status);
  $v->update(['status'=>'published']);
  $this->post('/admin/forms/preview',['file'=>UploadedFile::fake()->createWithContent('forms.csv',$csv)])->assertSessionHasErrors('file');
 }
}
