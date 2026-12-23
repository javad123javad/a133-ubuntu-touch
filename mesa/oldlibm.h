/* The PC's C library is newer than Ubuntu Touch's: use the functions as they were before 2.43 */
__asm__(".symver asinf,asinf@GLIBC_2.17\n.symver acosf,acosf@GLIBC_2.17\n.symver atan2f,atan2f@GLIBC_2.17");
