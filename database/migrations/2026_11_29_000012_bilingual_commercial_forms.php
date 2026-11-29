<?php
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;
return new class extends Migration {
 public function up():void {Schema::table('variants',function(Blueprint $t){$t->string('form_ar')->nullable();$t->text('description_ar')->nullable();$t->json('specifications_ar')->nullable();$t->json('packaging_ar')->nullable();});}
 public function down():void {Schema::table('variants',function(Blueprint $t){$t->dropColumn(['form_ar','description_ar','specifications_ar','packaging_ar']);});}
};
